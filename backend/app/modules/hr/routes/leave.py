"""HR & Administration — leave types, balances and requests.

Owner: Agent C. HR-management endpoints use `Depends(require_hr)`;
self-service endpoints use `Depends(get_current_user)` (see
app/modules/hr/services/access.py). Business rules live in
app/modules/hr/services/leave.py."""
from app.core.like import like_escape
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Response, UploadFile
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core import visibility
from app.core.audit import record_audit
from app.core.config import settings
from app.core.sequential_id import next_sequential_id
from app.core.safe_errors import internal_error
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest, HrLeaveType, LEAVE_REQUEST_STATUSES
from app.modules.hr.schemas.leave import (
    HrLeaveBalanceAdjustPayload,
    HrLeaveBalanceAllotPayload,
    HrLeaveBalanceResponse,
    HrLeaveDayPortion,
    HrLeaveRequestDecisionPayload,
    HrLeaveRequestPreviewPayload,
    HrLeaveRequestPreviewResponse,
    HrLeaveRequestResponse,
    HrLeaveTypeCreate,
    HrLeaveTypeResponse,
    HrLeaveTypeUpdate,
)
from app.core.permission_registry import is_admin_user
from app.core.permissions import ensure_tab_action, require_feature_action
from app.modules.hr.services import approvals as hr_approvals
from app.modules.hr.services import role_events
from app.modules.hr.services.access import (
    can_decide, can_hr, ensure_can_decide, ensure_self_or_hr, is_hr_for, require_hr_tab, require_me_view,
)
from app.modules.hr.services.calendar import (
    CalendarCache, OWN_RECORD_MSG, is_own_record, login_active, person_name, profile_of_user, today_ist,
)
from app.modules.hr.services.leave import (
    ZERO,
    allot_year,
    apply_leave_to_attendance,
    ensure_paid_leave,
    evaluate_application,
    fmt_date,
    fmt_days,
    get_or_create_balance,
    leave_attendance_conflicts,
    remove_leave_attendance,
    supervisor_account_id,
    working_portions,
)
from app.modules.hr.services.period_lock import assert_open
from app.modules.hr.services.lookup import department_names, user_department_name, users_by_id
from app.utils.notifications import notify_user
from app.utils.sharepoint import download_file_content, upload_file_to_sharepoint

router = APIRouter(prefix="/hr/leave", tags=["HR"])

# HR-team gate for this file: hr app + Permission Matrix › HR › leave.
require_hr = require_hr_tab("leave")
require_hr_leave_edit = require_hr_tab("leave", "edit")
require_hr_leave_create = require_hr_tab("leave", "create")
# Leave › Allot & adjust balances feature (core/features/hr.py)
require_balance_allot = require_feature_action("hr", "leave", "balance_admin", "create")
require_balance_adjust = require_feature_action("hr", "leave", "balance_admin", "edit")
# Leave types live on the Masters tab.
require_hr_masters_create = require_hr_tab("masters", "create")
require_hr_masters_edit = require_hr_tab("masters", "edit")
# Read-only per-employee data also shown on Employees › profile › Leave.
require_hr_leave_read = require_hr_tab(("leave", "employees"))
# Who may open any leave request's detail/attachment as HR.
LEAVE_VIEW_TABS = ("leave", "approvals", "employees")

NOTIFY_TYPE = "hr_leave"
NOTIFY_ENTERED = "hr_leave_entered"  # supervisor's bell when HR enters leave for a no-login employee (register_direct)
ENTITY = "hr_leave_request"

# 404 of every /me endpoint when the signed-in account has no HR employee record (My HR is keyed on the record).
NO_RECORD_MESSAGE = (
    "No HR employee record is attached to your account, so there is nothing to show here. "
    "Ask HR to attach your account to your employee record (Organization > Users > your name > Link HR employee)."
)


def _my_record(db: Session, user: User) -> HrEmployeeProfile:
    profile = profile_of_user(db, user.id)
    if profile is None:
        raise HTTPException(status_code=404, detail=NO_RECORD_MESSAGE)
    return profile


def _is_own(user: User, req_user_id: int | None, req_profile_id: int | None, my_pid: int | None) -> bool:
    """The row is the signed-in person's: their account is on it, or it sits on the HR record attached to them."""
    return (req_user_id is not None and req_user_id == user.id) or (my_pid is not None and req_profile_id == my_pid)


# ─────────────────────────────── Leave types ───────────────────────────────
@router.get("/types", response_model=list[HrLeaveTypeResponse])
async def list_leave_types(
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    # Shared lookup inside HR (My HR apply form, Leave, Masters): the hr app
    # (router-level require_hr_module) is enough to read active types.
    user: User = Depends(get_current_user),
):
    # The company's one leave type (owner, 2026-12-04): made on first use, no migration.
    ensure_paid_leave(db)
    db.commit()
    q = db.query(HrLeaveType)
    if not (include_inactive and is_hr_for(user, ("leave", "masters"))):
        q = q.filter(HrLeaveType.is_active.is_(True))
    return q.order_by(HrLeaveType.sort_order.asc(), HrLeaveType.name.asc()).all()


# Leave types are always paid and carry no per-type rules (owner, 2026-12-04):
# the schemas accept code, name, annual quota, half days, order and active only.
@router.post("/types", response_model=HrLeaveTypeResponse)
async def create_leave_type(payload: HrLeaveTypeCreate, db: Session = Depends(get_db), _user: User = Depends(require_hr_masters_create)):
    if db.query(HrLeaveType).filter(HrLeaveType.code == payload.code).first():
        raise HTTPException(status_code=409, detail=f"Leave type code '{payload.code}' is already used. Pick a different code.")
    lt = HrLeaveType(**payload.model_dump(), is_paid=True)
    db.add(lt)
    db.commit()
    db.refresh(lt)
    return lt


@router.patch("/types/{type_id}", response_model=HrLeaveTypeResponse)
async def update_leave_type(type_id: int, payload: HrLeaveTypeUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_masters_edit)):
    lt = db.get(HrLeaveType, type_id)
    if not lt:
        raise HTTPException(status_code=404, detail=f"Leave type #{type_id} doesn't exist. Refresh the page — it may have been removed.")
    data = payload.model_dump(exclude_unset=True)
    if "code" in data and data["code"] and data["code"] != lt.code:
        if db.query(HrLeaveType).filter(HrLeaveType.code == data["code"], HrLeaveType.id != lt.id).first():
            raise HTTPException(status_code=409, detail=f"Leave type code '{data['code']}' is already used. Pick a different code.")
    for k, v in data.items():
        if v is None:
            continue
        setattr(lt, k, v)
    lt.is_paid = True
    db.commit()
    db.refresh(lt)
    return lt


@router.delete("/types/{type_id}")
async def delete_leave_type(type_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr_tab("masters"))):
    """Delete a leave type that was never used (added by mistake). Once a balance was allotted or
    leave was applied under it, it is kept — deactivate it instead (HR › Masters › Edit)."""
    from app.core.permissions import ensure_can_delete

    lt = db.get(HrLeaveType, type_id)
    if not lt:
        raise HTTPException(status_code=404, detail=f"Leave type #{type_id} doesn't exist. It may already have been deleted — refresh the page.")
    ensure_can_delete(user, lt, "hr", "masters", what="leave type")
    uses = []
    n = db.query(HrLeaveBalance).filter(HrLeaveBalance.leave_type_id == type_id).count()
    if n:
        uses.append(f"{n} leave balance{'' if n == 1 else 's'}")
    n = db.query(HrLeaveRequest).filter(HrLeaveRequest.leave_type_id == type_id).count()
    if n:
        uses.append(f"{n} leave request{'' if n == 1 else 's'}")
    if uses:
        raise HTTPException(status_code=409, detail=(
            f"Leave type '{lt.code}' can't be deleted because it is used by {' and '.join(uses)}. Deactivate it instead "
            "so it can't be applied for any more, while balances and past leave stay intact."))
    record_audit(db, entity_type="hr_leave_type", entity_id=lt.id, action="delete", module_key="hr",
                 summary=f"Leave type {lt.code} — {lt.name} deleted (never used)", user_id=user.id)
    db.delete(lt)
    db.commit()
    return {"ok": True}


# ─────────────────────────────── Balances ───────────────────────────────
def _people(db: Session, rows) -> tuple[dict[int, HrEmployeeProfile], dict[int, User]]:
    """HR records and attached accounts for rows that carry `profile_id` / `user_id`."""
    pids = {r.profile_id for r in rows if r.profile_id}
    profiles = {p.id: p for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_(pids)).all()} if pids else {}
    users = users_by_id(db, [p.user_id for p in profiles.values()] + [r.user_id for r in rows])
    return profiles, users


def _record_from_ids(db: Session, profile_id: int | None, user_id: int | None, what: str) -> HrEmployeeProfile:
    """The HR record named by `profile_id` (preferred) or, for one more release, by the account `user_id`."""
    if profile_id:
        p = db.get(HrEmployeeProfile, profile_id)
        if not p:
            raise HTTPException(status_code=404, detail=f"HR employee record #{profile_id} doesn't exist. Pick the employee again from the list.")
        return p
    if user_id:
        p = profile_of_user(db, user_id)
        if p is None:
            raise HTTPException(
                status_code=404,
                detail=f"Employee #{user_id} has no HR employee record, so {what} can't be done for them. Attach their account to an "
                       "HR record (Organization > Users > their name > Link HR employee) or pick the HR record itself.",
            )
        return p
    raise HTTPException(status_code=400, detail="Pick the employee first: send profile_id (the HR employee record) in the request.")


def _balance_responses(db: Session, rows: list[HrLeaveBalance]) -> list[HrLeaveBalanceResponse]:
    profiles, users = _people(db, rows)
    depts = department_names(db)
    types = {t.id: t for t in db.query(HrLeaveType).all()}
    pend: dict[tuple[int, int, int], Decimal] = {}
    pids = {r.profile_id for r in rows if r.profile_id}
    if rows and pids:
        years = {r.year for r in rows}
        for req in db.query(HrLeaveRequest).filter(HrLeaveRequest.status == "pending", HrLeaveRequest.profile_id.in_(pids)).all():
            if req.from_date.year in years:
                key = (req.profile_id, req.leave_type_id, req.from_date.year)
                pend[key] = pend.get(key, ZERO) + Decimal(req.days)
    out = []
    for r in rows:
        p, t = profiles.get(r.profile_id), types.get(r.leave_type_id)
        u = users.get(((p.user_id if p is not None and p.user_id else r.user_id) or 0))
        name = person_name(p, u) if (p is not None or u is not None) else None
        out.append(HrLeaveBalanceResponse(
            id=r.id, user_id=u.id if u else r.user_id, profile_id=r.profile_id, employee_name=name,
            has_login=bool(p.user_id) if p is not None else u is not None,
            login_active=login_active(u), leave_type_id=r.leave_type_id, year=r.year,
            opening=r.opening, allotted=r.allotted, adjusted=r.adjusted, used=r.used, available=r.available,
            pending=pend.get((r.profile_id, r.leave_type_id, r.year), ZERO), updated_at=r.updated_at,
            user_name=name, user_email=(u.email if u else (p.work_email if p else None)),
            employee_code=p.employee_code if p else None, department_name=user_department_name(u, p, depts),
            leave_type_code=t.code if t else None, leave_type_name=t.name if t else None, is_paid=t.is_paid if t else None,
        ))
    return out


@router.get("/balances/me", response_model=list[HrLeaveBalanceResponse])
async def my_balances(
    year: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_me_view),
):
    year = year or today_ist().year
    profile = _my_record(db, user)
    rows = db.query(HrLeaveBalance).filter(HrLeaveBalance.profile_id == profile.id, HrLeaveBalance.year == year).all()
    return _balance_responses(db, rows)


@router.get("/balances", response_model=list[HrLeaveBalanceResponse])
async def list_balances(
    year: int | None = Query(None),
    profile_id: int | None = Query(None),
    user_id: int | None = Query(None),
    leave_type_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_leave_read),
):
    year = year or today_ist().year
    P = HrEmployeeProfile
    q = db.query(HrLeaveBalance).filter(HrLeaveBalance.year == year, HrLeaveBalance.profile_id.isnot(None))
    scope = hr_approvals.record_scope_filter(db, _user)  # HR data access (people with and without a login)
    if scope is not None:
        q = q.filter(HrLeaveBalance.profile_id.in_(select(P.id).where(scope)))
    if profile_id:
        q = q.filter(HrLeaveBalance.profile_id == profile_id)
    elif user_id:  # an account: its attached record
        q = q.filter(HrLeaveBalance.profile_id == (db.query(P.id).filter(P.user_id == user_id).scalar() or -1))
    if leave_type_id:
        q = q.filter(HrLeaveBalance.leave_type_id == leave_type_id)
    if search and search.strip():
        term = f"%{like_escape(search.strip())}%"
        q = q.join(P, P.id == HrLeaveBalance.profile_id).outerjoin(User, User.id == P.user_id).filter(or_(
            P.full_name.ilike(term, escape="\\"), P.employee_code.ilike(term, escape="\\"), P.work_email.ilike(term, escape="\\"),
            User.name.ilike(term, escape="\\"), User.email.ilike(term, escape="\\"),
        ))
    rows = q.all()
    res = _balance_responses(db, rows)
    res.sort(key=lambda r: ((r.user_name or "").lower(), r.leave_type_code or ""))
    return res


@router.post("/balances/allot")
async def allot_balances(payload: HrLeaveBalanceAllotPayload, db: Session = Depends(get_db), user: User = Depends(require_balance_allot)):
    summary = allot_year(db, payload.year, user, payload.leave_type_ids, payload.prorate_joiners)
    record_audit(
        db, entity_type="hr_leave_balance", entity_id=None, action="allotted", module_key="hr",
        summary=f"Allotted {payload.year} leave ({', '.join(summary['leave_types'])}): {summary['created']} created, {summary['updated']} updated",
        new_value=summary, user_id=user.id,
    )
    db.commit()
    return summary


@router.post("/balances/adjust", response_model=HrLeaveBalanceResponse)
async def adjust_balance(payload: HrLeaveBalanceAdjustPayload, db: Session = Depends(get_db), user: User = Depends(require_balance_adjust)):
    target = _record_from_ids(db, payload.profile_id, payload.user_id, "a leave balance adjustment")
    account = db.get(User, target.user_id) if target.user_id else None
    name = person_name(target, account)
    hr_approvals.ensure_record_in_scope(db, user, target)  # HR data access
    if not is_admin_user(user) and is_own_record(user, target):  # four-eyes: nobody adjusts their own balance
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    lt = db.get(HrLeaveType, payload.leave_type_id)
    if not lt:
        raise HTTPException(status_code=404, detail=f"Leave type #{payload.leave_type_id} doesn't exist. Pick a leave type from the list.")
    bal = get_or_create_balance(db, target.id, lt.id, payload.year, user.id, lock=True)
    before = {"adjusted": str(bal.adjusted), "available": str(bal.available)}
    new_adjusted = Decimal(bal.adjusted) + payload.delta
    new_available = Decimal(bal.opening) + Decimal(bal.allotted) + new_adjusted - Decimal(bal.used)
    if new_available < 0:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{name}'s {lt.name} balance for {payload.year} is {fmt_days(bal.available)}; deducting "
                f"{fmt_days(abs(payload.delta))} would make it negative. Deduct at most {fmt_days(bal.available)}."
            ),
        )
    bal.adjusted = new_adjusted
    bal.updated_by_id = user.id
    db.flush()
    record_audit(
        db, entity_type="hr_leave_balance", entity_id=bal.id, action="adjusted", module_key="hr",
        summary=f"{'+' if payload.delta > 0 else ''}{payload.delta} {lt.code} for {name} ({payload.year}): {payload.reason}",
        old_value=before, new_value={"adjusted": str(bal.adjusted), "available": str(bal.available), "delta": str(payload.delta), "reason": payload.reason},
        user_id=user.id,
    )
    if target.user_id:  # a person with no login has no bell to ring
        notify_user(
            db, target.user_id, "Leave balance adjusted",
            f"HR {'added' if payload.delta > 0 else 'deducted'} {fmt_days(abs(payload.delta))} of {lt.name} for {payload.year}. Reason: {payload.reason}",
            NOTIFY_TYPE, "hr_leave_balance", bal.id,
        )
    db.commit()
    db.refresh(bal)
    return _balance_responses(db, [bal])[0]


# ─────────────────────────────── Requests ───────────────────────────────
def _may_cancel(user: User, own: bool) -> bool:
    """Own request: withdrawing it is hr:me:edit (not a delete). Someone
    else's: HR with hr:leave:edit."""
    return can_hr(user, "me", "edit") if own else can_hr(user, "leave", "edit")


def _can_cancel(user: User, req: HrLeaveRequest, own: bool) -> bool:
    if req.status == "pending":
        return _may_cancel(user, own)
    if req.status == "approved" and req.from_date > today_ist():
        return _may_cancel(user, own)
    return False


def _can_decide(db: Session, viewer: User, r: HrLeaveRequest, areqs: dict) -> bool:
    """Engine-routed requests: whoever the engine lets act now. Requests from
    before the cut-over (no engine request): the legacy access.can_decide."""
    if r.status != "pending":
        return False
    if r.id in areqs:
        return hr_approvals.can_decide_engine(db, viewer, areqs[r.id])
    return can_decide(viewer, r.approver_id, r.user_id, "approve", ("leave",))


def _request_responses(db: Session, rows: list[HrLeaveRequest], viewer: User) -> list[HrLeaveRequestResponse]:
    areqs = hr_approvals.latest_by_entity(db, ENTITY, [r.id for r in rows])
    profiles, _u = _people(db, rows)
    users = users_by_id(db, [p.user_id for p in profiles.values()] + [r.user_id for r in rows] + [r.approver_id for r in rows]
                        + [r.decided_by_id for r in rows] + [r.entered_by_id for r in rows])
    depts = department_names(db)
    types = {t.id: t for t in db.query(HrLeaveType).all()}
    mine = profile_of_user(db, viewer.id)
    my_pid = mine.id if mine is not None else None
    out = []
    for r in rows:
        p, t = profiles.get(r.profile_id), types.get(r.leave_type_id)
        u = users.get(((p.user_id if p is not None and p.user_id else r.user_id) or 0))
        a, d, e = users.get(r.approver_id or 0), users.get(r.decided_by_id or 0), users.get(r.entered_by_id or 0)
        name = person_name(p, u) if (p is not None or u is not None) else None
        resp = HrLeaveRequestResponse.model_validate(r).model_copy(update={
            "employee_name": name, "has_login": bool(p.user_id) if p is not None else u is not None,
            "login_active": login_active(u),
            "entered_by_name": (e.name or e.email) if e else None,
            "user_name": name, "user_email": u.email if u else (p.work_email if p else None),
            "employee_code": p.employee_code if p else None, "department_name": user_department_name(u, p, depts),
            "leave_type_code": t.code if t else None, "leave_type_name": t.name if t else None,
            "approver_name": a.name if a else None, "decided_by_name": d.name if d else None,
            "attachment_name": r.attachment_path.rsplit("/", 1)[-1] if r.attachment_path else None,
            "can_decide": _can_decide(db, viewer, r, areqs),
            "can_cancel": _can_cancel(viewer, r, _is_own(viewer, r.user_id, r.profile_id, my_pid)),
            "approval_request_id": areqs[r.id].id if r.id in areqs else None,
        })
        out.append(resp)
    return out


def _load_request(db: Session, request_id: int, lock: bool = False) -> HrLeaveRequest:
    """`lock=True` for approve/reject/cancel: SELECT ... FOR UPDATE so two
    people acting on the same request at once are serialised and the second
    sees the first one's status (no double balance deduction)."""
    if lock:
        req = db.query(HrLeaveRequest).filter(HrLeaveRequest.id == request_id).with_for_update().populate_existing().first()
    else:
        req = db.get(HrLeaveRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Leave request #{request_id} doesn't exist. Refresh the list — it may have been removed.")
    return req


def _record_of_request(db: Session, req: HrLeaveRequest) -> HrEmployeeProfile:
    """The HR record a request belongs to. An old request that was written before leave moved onto the record
    gets its record from the account on it; with none the request can't be processed."""
    p = db.get(HrEmployeeProfile, req.profile_id) if req.profile_id else None
    if p is None and req.user_id:
        p = profile_of_user(db, req.user_id)
        if p is not None:
            req.profile_id = p.id
    if p is None:
        raise HTTPException(
            status_code=409,
            detail=f"{req.request_no} belongs to an account that has no HR employee record, so it can't be processed. "
                   "Attach the account to an HR record (Organization > Users > their name > Link HR employee), or reject the request.",
        )
    return p


def _ensure_can_view(db: Session, user: User, req: HrLeaveRequest) -> None:
    mine = profile_of_user(db, user.id)
    if user.id == req.approver_id or _is_own(user, req.user_id, req.profile_id, mine.id if mine else None):
        return
    # The supervisor named on the person's record (their bell links here when HR enters leave for them).
    rec = db.get(HrEmployeeProfile, req.profile_id) if req.profile_id else None
    if rec is not None and supervisor_account_id(db, rec) == user.id:
        return
    if is_hr_for(user, LEAVE_VIEW_TABS):
        hr_approvals.ensure_scope_unless_party(db, user, req, req.user_id, req.approver_id)
        return
    if hr_approvals.can_decide_engine(db, user, hr_approvals.open_request(db, ENTITY, req.id)):
        return  # an engine approver / delegate / escalation target of this request
    raise HTTPException(
        status_code=403,
        detail="You can only view your own leave requests or ones waiting for your approval. Ask HR if you need access to this one.",
    )


def _apply_filters(q, status, leave_type_id, date_from, date_to):
    if status:
        if status not in LEAVE_REQUEST_STATUSES:
            raise HTTPException(status_code=400, detail=f"Unknown status '{status}'. Use one of: {', '.join(LEAVE_REQUEST_STATUSES)}.")
        q = q.filter(HrLeaveRequest.status == status)
    if leave_type_id:
        q = q.filter(HrLeaveRequest.leave_type_id == leave_type_id)
    if date_from:
        q = q.filter(HrLeaveRequest.to_date >= date_from)
    if date_to:
        q = q.filter(HrLeaveRequest.from_date <= date_to)
    return q


@router.get("/requests/me", response_model=list[HrLeaveRequestResponse])
async def my_requests(
    status: str | None = Query(None),
    year: int | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_me_view),
):
    profile = _my_record(db, user)
    q = _apply_filters(db.query(HrLeaveRequest).filter(HrLeaveRequest.profile_id == profile.id), status, None, None, None)
    if year:
        q = q.filter(HrLeaveRequest.from_date >= date(year, 1, 1), HrLeaveRequest.from_date <= date(year, 12, 31))
    rows = q.order_by(HrLeaveRequest.from_date.desc(), HrLeaveRequest.id.desc()).limit(500).all()
    return _request_responses(db, rows, user)


@router.get("/requests/pending-for-me", response_model=list[HrLeaveRequestResponse])
async def pending_for_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Engine-routed requests: the engine's inbox (approver / delegate /
    # escalation target). Pre-engine requests: the captured approver, plus HR
    # for requests with no approver.
    if is_hr_for(user, "approvals"):
        legacy = or_(HrLeaveRequest.approver_id == user.id, HrLeaveRequest.approver_id.is_(None))
    else:
        legacy = HrLeaveRequest.approver_id == user.id
    legacy = and_(legacy, HrLeaveRequest.id.notin_(hr_approvals.engine_tracked_ids(ENTITY)))
    engine_ids = hr_approvals.inbox_ids(db, user, ENTITY)
    q = db.query(HrLeaveRequest).filter(HrLeaveRequest.status == "pending",
                                        or_(HrLeaveRequest.user_id.is_(None), HrLeaveRequest.user_id != user.id))
    q = q.filter(or_(legacy, HrLeaveRequest.id.in_(engine_ids)) if engine_ids else legacy)
    rows = q.order_by(HrLeaveRequest.from_date.asc()).all()
    return _request_responses(db, rows, user)


@router.get("/requests", response_model=list[HrLeaveRequestResponse])
async def list_requests(
    status: str | None = Query(None),
    profile_id: int | None = Query(None),
    user_id: int | None = Query(None),
    leave_type_id: int | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    search: str | None = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr_leave_read),
):
    P = HrEmployeeProfile
    q = db.query(HrLeaveRequest).filter(HrLeaveRequest.profile_id.isnot(None))
    scope = hr_approvals.row_scope_filter(db, user, HrLeaveRequest)  # HR data access (people with and without a login)
    if scope is not None:
        inbox = hr_approvals.inbox_ids(db, user, ENTITY)
        q = q.filter(or_(scope, HrLeaveRequest.id.in_(inbox)) if inbox else scope)
    q = _apply_filters(q, status, leave_type_id, date_from, date_to)
    if profile_id:
        q = q.filter(HrLeaveRequest.profile_id == profile_id)
    elif user_id:  # an account: its attached record
        q = q.filter(HrLeaveRequest.profile_id == (db.query(P.id).filter(P.user_id == user_id).scalar() or -1))
    if search and search.strip():
        term = f"%{like_escape(search.strip())}%"
        q = q.join(P, P.id == HrLeaveRequest.profile_id).outerjoin(User, User.id == P.user_id).filter(
            or_(P.full_name.ilike(term, escape="\\"), P.employee_code.ilike(term, escape="\\"), P.work_email.ilike(term, escape="\\"),
                User.name.ilike(term, escape="\\"), User.email.ilike(term, escape="\\"), HrLeaveRequest.request_no.ilike(term, escape="\\"))
        )
    rows = q.order_by(HrLeaveRequest.from_date.desc(), HrLeaveRequest.id.desc()).limit(limit).all()
    return _request_responses(db, rows, user)


def _resolve_applicant(db: Session, user: User, user_id: int | None, profile_id: int | None = None) -> tuple[HrEmployeeProfile, User | None]:
    """(HR record, its account or None) leave is applied for. Applying for yourself is self-service (hr:me:create
    - NOT hr:leave:create) and needs the HR record attached to your account; applying for someone else is HR work
    (hr:leave:create) inside HR's data access. The caller decides what to do with a record that has no active login."""
    mine = profile_of_user(db, user.id)
    target = None
    if profile_id:
        target = _record_from_ids(db, profile_id, None, "leave")
    elif user_id and user_id != user.id:
        target = _record_from_ids(db, None, user_id, "leave")
    if target is None or target.user_id == user.id:
        ensure_tab_action(user, "hr", "me", "create")
        if mine is None:
            raise HTTPException(status_code=404, detail=NO_RECORD_MESSAGE)
        return mine, user
    if not can_hr(user, "leave", "create"):
        raise HTTPException(status_code=403, detail="Only HR with 'Create' permission on HR & Administration › Leave can apply leave on behalf of another employee. Apply for yourself, or ask an admin to add that permission to one of your roles in Organization › Role & Permissions.")
    account = db.get(User, target.user_id) if target.user_id else None
    name = person_name(target, account)
    if target.employment_status == "exited":
        raise HTTPException(status_code=400, detail=f"{name} has exited, so leave can't be applied or entered for them. Pick an employee who is still employed.")
    hr_approvals.ensure_record_in_scope(db, user, target)  # HR data access
    return target, account


def _ensure_linked_applicant(profile: HrEmployeeProfile, account: User | None, user: User) -> None:
    """Leave of someone else goes through approval only when that person has a working login; otherwise HR enters it."""
    if account is user or login_active(account):
        return
    name = person_name(profile, account)
    why = "has no portal login" if account is None else "has an inactive portal account"
    raise HTTPException(
        status_code=409,
        detail=f"{name} {why}, so their leave has no approval step. Enter it for them with 'Enter leave for employee' "
               "(HR > Leave), which saves it as approved at once and deducts the balance.",
    )


@router.post("/requests/preview", response_model=HrLeaveRequestPreviewResponse)
async def preview_request(payload: HrLeaveRequestPreviewPayload, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile, account = _resolve_applicant(db, user, payload.user_id, payload.profile_id)
    cache = CalendarCache(db)
    ctx = cache.context(account, profile)
    lt = db.get(HrLeaveType, payload.leave_type_id)
    ev = evaluate_application(
        db, cache, ctx, lt, payload.from_date, payload.to_date, payload.from_session, payload.to_session,
        has_attachment=payload.has_attachment, third_person=account is not user,
    )
    # A linked employee's approver is their reporting manager; a person with no login has no approval, and the
    # supervisor named on their record is only told.
    approver_uid = account.reporting_manager_id if login_active(account) else supervisor_account_id(db, profile)
    approver = db.get(User, approver_uid) if approver_uid else None
    return HrLeaveRequestPreviewResponse(
        days=ev.days,
        breakdown=[HrLeaveDayPortion(date=p.date, kind=p.kind, portion=p.portion, holiday_name=p.holiday_name) for p in ev.breakdown],
        errors=ev.errors, warnings=ev.warnings, document_required=ev.document_required,
        balance_checked=ev.balance_checked, balance_available=ev.balance_available, balance_pending=ev.balance_pending,
        approver_id=approver.id if approver else None, approver_name=approver.name if approver else None,
        profile_id=profile.id, employee_name=ctx.name, has_login=bool(profile.user_id),
        login_active=login_active(account),
    )


async def _store_attachment(req: HrLeaveRequest, file: UploadFile) -> None:
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(
            status_code=503,
            detail="Attachments can't be stored because SharePoint isn't configured on the server (SHAREPOINT_SITE_ID is empty). Ask IT to configure it, or submit without the attachment if it isn't mandatory.",
        )
    folder = f"{settings.SHAREPOINT_FOLDER}/hr/leave/{req.id}"
    try:
        result = await upload_file_to_sharepoint(settings.SHAREPOINT_SITE_ID, folder, file)
    except HTTPException:
        raise
    except Exception as exc:  # network / Graph errors
        raise internal_error(f"Uploading '{file.filename}' to SharePoint failed. Nothing was saved.", exc,
                             "Try again in a minute, or ask IT to check the SharePoint connection.", 502)
    req.attachment_path = result.get("path")
    req.attachment_url = result.get("webUrl")


def _stored_sessions(from_date: date, to_date: date, from_session: str, to_session: str) -> tuple[str, str]:
    """Single day: store the one session count_leave_days used (from_session unless it is 'full', then
    to_session) so approval recounts the same days."""
    return (
        from_session if from_date != to_date or from_session != "full" else to_session,
        to_session if from_date != to_date else (from_session if from_session != "full" else to_session),
    )


@router.post("/requests", response_model=HrLeaveRequestResponse)
async def apply_leave(
    leave_type_id: int = Form(...),
    from_date: date = Form(...),
    to_date: date = Form(...),
    from_session: str = Form("full"),
    to_session: str = Form("full"),
    reason: str | None = Form(None),
    contact_during_leave: str | None = Form(None),
    user_id: int | None = Form(None),
    profile_id: int | None = Form(None),
    attachment: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    background_tasks: BackgroundTasks = None,
):
    profile, applicant = _resolve_applicant(db, user, user_id, profile_id)
    _ensure_linked_applicant(profile, applicant, user)
    # Role-wise visibility (core/features/hr.py): half-day sessions the actor's roles may pick.
    for session in (from_session, to_session):
        visibility.ensure_option_allowed(user, "hr:leave", "session", session)
    if attachment is not None and not attachment.filename:
        attachment = None
    if not (reason or "").strip():
        raise HTTPException(status_code=400, detail="Give a reason for the leave so your approver can decide. Add a short reason and submit again.")
    cache = CalendarCache(db)
    ctx = cache.context(applicant, profile)
    lt = db.get(HrLeaveType, leave_type_id)
    ev = evaluate_application(db, cache, ctx, lt, from_date, to_date, from_session, to_session,
                              has_attachment=attachment is not None, third_person=applicant.id != user.id)
    if ev.errors:
        raise HTTPException(status_code=400, detail=" ".join(ev.errors))

    stored_from, stored_to = _stored_sessions(from_date, to_date, from_session, to_session)
    req = HrLeaveRequest(
        request_no=next_sequential_id(db, prefix=f"LV-{today_ist().year}-", column=HrLeaveRequest.request_no),
        user_id=applicant.id, profile_id=profile.id, leave_type_id=lt.id, from_date=from_date, to_date=to_date,
        from_session=stored_from, to_session=stored_to,
        days=ev.days, reason=reason.strip(), contact_during_leave=(contact_during_leave or "").strip() or None,
        status="pending", approver_id=applicant.reporting_manager_id,
    )
    db.add(req)
    db.flush()
    # Route through Organization › Approval Workflows (default: reporting
    # manager + HR approvers). The engine notifies the approvers, and refuses
    # with the exact reason when nobody can approve — before any upload.
    appr = hr_approvals.submit(
        db, hr_approvals.LEAVE_KEY, entity_id=req.id, requester=applicant,
        title=f"{lt.name} — {ctx.name}, {fmt_days(ev.days)} from {fmt_date(from_date)}", reference=req.request_no,
        context={"days": float(ev.days), "leave_type": lt.code, "is_paid": bool(lt.is_paid)},
    )
    if attachment is not None:
        try:
            await _store_attachment(req, attachment)
        except HTTPException:
            db.rollback()
            raise
    msg = f"{ctx.name} applied for {fmt_days(ev.days)} of {lt.name} ({fmt_date(from_date)} to {fmt_date(to_date)}), {req.request_no}."
    if applicant.id != user.id:
        notify_user(db, applicant.id, "Leave applied on your behalf", f"{user.name} applied {req.request_no} for you. {msg}", NOTIFY_TYPE, ENTITY, req.id)
    # Role event (core/events/hr.py) for HR approvers who opted in; the
    # engine already pinged the routed approvers.
    role_events.fire(
        db, background_tasks, "leave_submitted", title=f"Leave waiting for approval — {req.request_no}",
        message=f"{msg} Reason: {req.reason}. Approve or reject it under HR › Approvals.",
        entity_type=ENTITY, entity_id=req.id, actor=user, can_open=role_events.employee_opener(db, applicant),
        skip={applicant.id} | role_events.approver_ids(appr),
    )
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]


@router.post("/requests/for-employee", response_model=HrLeaveRequestResponse)
async def enter_leave_for_employee(
    profile_id: int = Form(...),
    leave_type_id: int = Form(...),
    from_date: date = Form(...),
    to_date: date = Form(...),
    from_session: str = Form("full"),
    to_session: str = Form("full"),
    reason: str | None = Form(None),
    contact_during_leave: str | None = Form(None),
    attachment: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr_leave_create),
):
    """HR enters leave for an employee who has no portal login (owner, 2026-12-08). There is nobody to approve it,
    so it is saved as approved at once: balance deducted, days marked on leave, "Entered by <HR user>" recorded,
    and the person's supervisor gets a bell. Someone with a working login applies from My HR instead."""
    profile = db.get(HrEmployeeProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"HR employee record #{profile_id} doesn't exist. Pick the employee again from the list.")
    hr_approvals.ensure_record_in_scope(db, user, profile)  # HR data access first: refusals below name the person
    if not is_admin_user(user) and is_own_record(user, profile):  # four-eyes
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    account = db.get(User, profile.user_id) if profile.user_id else None
    name = person_name(profile, account)
    if login_active(account):
        raise HTTPException(status_code=409, detail=f"{name} has a portal login, so they apply from My HR > Leave.")
    if profile.employment_status == "exited":
        raise HTTPException(status_code=400, detail=f"{name} has exited, so leave can't be entered for them. Pick an employee who is still employed.")
    for session in (from_session, to_session):
        visibility.ensure_option_allowed(user, "hr:leave", "session", session)
    if attachment is not None and not attachment.filename:
        attachment = None
    if not (reason or "").strip():
        raise HTTPException(status_code=400, detail=f"Give a reason for {name}'s leave so it is on record. Add a short reason and save again.")
    cache = CalendarCache(db)
    ctx = cache.context(account, profile)
    lt = db.get(HrLeaveType, leave_type_id)
    ev = evaluate_application(db, cache, ctx, lt, from_date, to_date, from_session, to_session,
                              has_attachment=attachment is not None, third_person=True)
    if ev.errors:
        raise HTTPException(status_code=400, detail=" ".join(ev.errors))

    for portion in working_portions(ev.breakdown):  # a locked payroll month refuses before anything is written
        assert_open(db, profile.id, portion.date)
    stored_from, stored_to = _stored_sessions(from_date, to_date, from_session, to_session)
    req = HrLeaveRequest(
        request_no=next_sequential_id(db, prefix=f"LV-{today_ist().year}-", column=HrLeaveRequest.request_no),
        user_id=profile.user_id, profile_id=profile.id, leave_type_id=lt.id, from_date=from_date, to_date=to_date,
        from_session=stored_from, to_session=stored_to,
        days=ev.days, reason=reason.strip(), contact_during_leave=(contact_during_leave or "").strip() or None,
        status="pending", approver_id=None, entered_by_id=user.id,
    )
    db.add(req)
    db.flush()
    if attachment is not None:
        try:
            await _store_attachment(req, attachment)
        except HTTPException:
            db.rollback()
            raise
    # Same checks and the same effects as an approval: recount, balance, attendance clash, period lock.
    _approve_pending(db, req, user, None, notify=False, entered=True)
    supervisor_id = supervisor_account_id(db, profile)
    if supervisor_id and supervisor_id != user.id:
        notify_user(
            db, supervisor_id, f"Leave entered for {name}",
            f"{user.name} entered {fmt_days(req.days)} of {lt.name} for {name} ({fmt_date(from_date)} to {fmt_date(to_date)}), "
            f"{req.request_no}, and it is approved. Reason: {req.reason}.",
            NOTIFY_ENTERED, ENTITY, req.id,
        )
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]


@router.get("/requests/{request_id}", response_model=HrLeaveRequestResponse)
async def get_request(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    req = _load_request(db, request_id)
    _ensure_can_view(db, user, req)
    return _request_responses(db, [req], user)[0]


@router.post("/requests/{request_id}/attachment", response_model=HrLeaveRequestResponse)
async def upload_request_attachment(
    request_id: int,
    attachment: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    req = _load_request(db, request_id)
    mine = profile_of_user(db, user.id)
    own = _is_own(user, req.user_id, req.profile_id, mine.id if mine else None)
    if not own and not is_hr_for(user, "leave"):
        raise HTTPException(status_code=403, detail="Only the employee who applied, or HR with access to HR & Administration › Leave, can attach documents to this leave request.")
    ensure_self_or_hr(user, user.id if own else req.user_id, "edit", "leave", "edit")
    hr_approvals.ensure_scope_unless_party(db, user, req, req.user_id)  # HR acting on someone else's: data access
    if req.status != "pending":
        raise HTTPException(status_code=400, detail=f"{req.request_no} is already {req.status}, so its attachment can't be changed. Ask HR if a document must be added.")
    await _store_attachment(req, attachment)
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]


@router.get("/requests/{request_id}/attachment")
async def download_request_attachment(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    req = _load_request(db, request_id)
    _ensure_can_view(db, user, req)
    if not req.attachment_path:
        raise HTTPException(status_code=404, detail=f"{req.request_no} has no attachment.")
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="SharePoint isn't configured on the server (SHAREPOINT_SITE_ID is empty), so the attachment can't be fetched. Ask IT to configure it.")
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, req.attachment_path)
    filename = req.attachment_path.rsplit("/", 1)[-1].replace('"', "")
    return Response(content=content, media_type=content_type, headers={"Content-Disposition": f'inline; filename="{filename}"'})


def _pending_or_400(req: HrLeaveRequest, verb: str) -> None:
    if req.status != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"{req.request_no} is already {req.status}, so it can't be {verb}. Refresh the page to see its latest status.",
        )


def _approve_pending(db: Session, req: HrLeaveRequest, user: User, remarks: str | None, notify: bool = True, entered: bool = False) -> None:
    """Approve a pending leave: recount, check the balance and attendance,
    deduct, mark the days on leave. Used by the engine's on_decided, by the
    legacy path for requests submitted before the engine cut-over, and by
    HR entering leave for an employee with no login (`entered=True`)."""
    _pending_or_400(req, "approved")
    lt = db.get(HrLeaveType, req.leave_type_id)
    profile = _record_of_request(db, req)
    if not is_admin_user(user) and is_own_record(user, profile):  # four-eyes
        raise HTTPException(status_code=403, detail=OWN_RECORD_MSG)
    applicant = db.get(User, profile.user_id) if profile.user_id else None
    name = person_name(profile, applicant)
    cache = CalendarCache(db)
    ctx = cache.context(applicant, profile)
    # Recount against today's calendar — HR may have added a holiday since.
    ev = evaluate_application(
        db, cache, ctx, lt, req.from_date, req.to_date, req.from_session, req.to_session,
        has_attachment=bool(req.attachment_path), exclude_request_id=req.id,
    )
    # Only balance problems block approval; other rules were checked at apply time.
    bal = get_or_create_balance(db, profile.id, lt.id, req.from_date.year, user.id, lock=True)
    if lt.is_paid:
        if Decimal(bal.available) < ev.days:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"{name}'s {lt.name} balance is now {fmt_days(bal.available)} but this leave needs "
                    f"{fmt_days(ev.days)}. " + (
                        "Pick fewer days, or adjust the balance first." if entered else
                        "Reject it and ask them to re-apply for fewer days, or ask HR to adjust the balance first.")
                ),
            )
    if ev.days <= 0:
        raise HTTPException(
            status_code=400,
            detail=f"Every date in {req.request_no} is now a weekly off or holiday, so there is nothing to approve. Reject it with that reason.",
        )
    clashes = leave_attendance_conflicts(db, req, working_portions(ev.breakdown))
    if clashes:
        raise HTTPException(
            status_code=409,
            detail=(
                f"{name}'s attendance already shows {', '.join(clashes)}, so approving {req.request_no} would "
                "overwrite days they were working. If those entries are wrong, clear them in HR > Attendance and "
                + ("save the leave again; otherwise pick dates without those days." if entered else
                   "approve again; otherwise reject and ask them to re-apply without those dates.")
            ),
        )
    req.days = ev.days
    bal.used = Decimal(bal.used) + ev.days
    bal.updated_by_id = user.id
    req.status = "approved"
    req.decided_by_id = user.id
    req.decided_at = datetime.now(timezone.utc)
    req.decision_remarks = (remarks or "").strip() or None
    apply_leave_to_attendance(db, req, lt, working_portions(ev.breakdown), user.id)
    if entered:
        summary = f"{user.name} entered {req.request_no} ({fmt_days(req.days)} {lt.code}) for {name}, who has no portal login; approved at once"
        record_audit(db, entity_type=ENTITY, entity_id=req.id, action="entered", module_key="hr", summary=summary, user_id=user.id)
    else:
        record_audit(
            db, entity_type=ENTITY, entity_id=req.id, action="approved", module_key="hr",
            summary=f"Approved {req.request_no} ({fmt_days(req.days)} {lt.code}) for {name}" + (f": {req.decision_remarks}" if req.decision_remarks else ""),
            user_id=user.id,
        )
    if notify and applicant is not None:
        notify_user(
            db, applicant.id, "Leave approved",
            f"{user.name} approved your {lt.name} {req.request_no} ({fmt_date(req.from_date)} to {fmt_date(req.to_date)}, {fmt_days(req.days)})."
            + (f" Remarks: {req.decision_remarks}" if req.decision_remarks else ""),
            NOTIFY_TYPE, ENTITY, req.id,
        )


def _reject_pending(db: Session, req: HrLeaveRequest, user: User, remarks: str, notify: bool = True, returned: bool = False) -> None:
    _pending_or_400(req, "rejected")
    req.status = "rejected"
    req.decided_by_id = user.id
    req.decided_at = datetime.now(timezone.utc)
    # Leave has no draft to edit: "returned for changes" ends it like a
    # rejection, and the employee applies again.
    req.decision_remarks = f"Returned for changes: {remarks}" if returned else remarks
    lt = db.get(HrLeaveType, req.leave_type_id)
    record_audit(
        db, entity_type=ENTITY, entity_id=req.id, action="rejected", module_key="hr",
        summary=f"{'Returned' if returned else 'Rejected'} {req.request_no}: {remarks}", user_id=user.id,
    )
    if notify and req.user_id:
        notify_user(
            db, req.user_id, "Leave rejected",
            f"{user.name} rejected your {lt.name if lt else 'leave'} {req.request_no}. Reason: {remarks}",
            NOTIFY_TYPE, ENTITY, req.id,
        )


def _on_leave_decided(db: Session, areq, outcome: str, actor: User) -> None:
    """Approval engine callback (hr.leave). The engine has already notified
    the employee, so no second notification here."""
    req = _load_request(db, areq.entity_id, lock=True)
    comment = hr_approvals.decision_comment(areq, actor)
    if outcome == "approved":
        _approve_pending(db, req, actor, comment, notify=False)
    elif outcome in ("rejected", "returned"):
        _reject_pending(db, req, actor, comment or "", notify=False, returned=outcome == "returned")
    elif outcome == "cancelled" and req.status == "pending":
        req.status = "cancelled"
        req.cancelled_at = datetime.now(timezone.utc)


hr_approvals.register_hr_type(
    hr_approvals.LEAVE_KEY, "leave", "Leave request", ENTITY, "/dashboard/hr/approvals", _on_leave_decided,
    description="Employee leave (HR › Leave). Approving deducts the balance and marks the days on leave.",
    context_fields={
        "days": {"label": "Days", "type": "number"},
        "leave_type": {"label": "Leave type code", "type": "text"},
        "is_paid": {"label": "Paid leave", "type": "bool"},
    },
)


@router.post("/requests/{request_id}/approve", response_model=HrLeaveRequestResponse)
async def approve_request(
    request_id: int,
    payload: HrLeaveRequestDecisionPayload | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    req = _load_request(db, request_id, lock=True)
    remarks = ((payload.remarks or "").strip() or None) if payload else None
    # Engine-routed: the engine decides who may act (manager, HR approvers,
    # delegates, escalation, admin stand-in) and calls _on_leave_decided.
    if not hr_approvals.decide(db, ENTITY, req.id, user, True, remarks, what="leave request", record_pending=req.status == "pending"):
        # Pre-engine request: routed approver passes on routing alone; anyone
        # else needs hr:approvals:approve or hr:leave:approve.
        ensure_can_decide(user, req.approver_id, req.user_id, "leave request", "approve", ("leave",))
        hr_approvals.ensure_scope_unless_party(db, user, req, req.user_id, req.approver_id)  # HR deciders: data access
        _approve_pending(db, req, user, remarks)
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]


@router.post("/requests/{request_id}/reject", response_model=HrLeaveRequestResponse)
async def reject_request(
    request_id: int,
    payload: HrLeaveRequestDecisionPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    req = _load_request(db, request_id, lock=True)
    remarks = (payload.remarks or "").strip()
    if not remarks:
        raise HTTPException(status_code=400, detail="Give a reason for rejecting so the employee knows what to change. Add remarks and try again.")
    if not hr_approvals.decide(db, ENTITY, req.id, user, False, remarks, what="leave request", record_pending=req.status == "pending"):
        ensure_can_decide(user, req.approver_id, req.user_id, "leave request", "reject", ("leave",))
        hr_approvals.ensure_scope_unless_party(db, user, req, req.user_id, req.approver_id)  # HR deciders: data access
        _reject_pending(db, req, user, remarks)
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]


@router.post("/requests/{request_id}/cancel", response_model=HrLeaveRequestResponse)
async def cancel_request(
    request_id: int,
    payload: HrLeaveRequestDecisionPayload | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    req = _load_request(db, request_id, lock=True)
    mine = profile_of_user(db, user.id)
    own = _is_own(user, req.user_id, req.profile_id, mine.id if mine else None)
    if not own and not is_hr_for(user, "leave"):
        raise HTTPException(status_code=403, detail="Only the employee who applied, or HR with access to HR & Administration › Leave, can cancel this leave request. Ask HR or an admin to grant the Leave tab in Users › Permission Matrix.")
    # Withdrawing your own request = hr:me:edit (not delete); HR cancelling
    # someone else's = hr:leave:edit.
    ensure_self_or_hr(user, user.id if own else req.user_id, "edit", "leave", "edit")
    hr_approvals.ensure_scope_unless_party(db, user, req, req.user_id)
    if req.status in ("rejected", "cancelled"):
        raise HTTPException(status_code=400, detail=f"{req.request_no} is already {req.status}; there is nothing to cancel.")
    if req.status == "pending":
        # Close the live approval so it leaves every approver's inbox.
        hr_approvals.withdraw(db, ENTITY, req.id, user, (payload.remarks or "").strip() or None if payload else None)
    lt = db.get(HrLeaveType, req.leave_type_id)
    was_approved = req.status == "approved"
    if was_approved:
        if req.from_date <= today_ist():
            # ERP lock: leave that has started is corrected by HR, not cancelled. A portal admin may still cancel it
            # (owner decision 2026-12-10) with a reason in the remarks; the balance and attendance are reversed below,
            # and never inside a month already locked for payroll.
            from app.core.admin_override import admin_override, is_admin
            from app.modules.hr.services.period_lock import assert_range_open

            lock = (f"{req.request_no} started on {fmt_date(req.from_date)}, so it can no longer be cancelled here. "
                    "Ask HR to correct the attendance and adjust the leave balance.")
            if not is_admin(user):
                raise HTTPException(status_code=400, detail=lock)
            if req.profile_id:
                assert_range_open(db, req.profile_id, req.from_date, req.to_date)
            admin_override(db, user, reason=(payload.remarks if payload else None), lock=lock, entity_type=ENTITY,
                           entity_id=req.id, module_key="hr", action="cancel",
                           summary=f"Approved leave {req.request_no} ({fmt_date(req.from_date)} to {fmt_date(req.to_date)}) cancelled after it started")
        profile = _record_of_request(db, req)
        bal = get_or_create_balance(db, profile.id, req.leave_type_id, req.from_date.year, user.id, lock=True)
        bal.used = max(ZERO, Decimal(bal.used) - Decimal(req.days))
        bal.updated_by_id = user.id
        remove_leave_attendance(db, req)
    req.status = "cancelled"
    req.cancelled_at = datetime.now(timezone.utc)
    note = (payload.remarks or "").strip() if payload and payload.remarks else ""
    record_audit(
        db, entity_type=ENTITY, entity_id=req.id, action="cancelled", module_key="hr",
        summary=f"Cancelled {req.request_no}" + (" (balance restored)" if was_approved else "") + (f": {note}" if note else ""),
        user_id=user.id,
    )
    applicant = db.get(User, req.user_id) if req.user_id else None
    record = db.get(HrEmployeeProfile, req.profile_id) if req.profile_id else None
    who = person_name(record, applicant)
    label = lt.name if lt else "leave"
    if own:
        target = req.decided_by_id if was_approved else req.approver_id
        if target and target != user.id:
            notify_user(db, target, "Leave cancelled", f"{who} cancelled {label} {req.request_no} ({fmt_date(req.from_date)} to {fmt_date(req.to_date)}).", NOTIFY_TYPE, ENTITY, req.id)
    elif req.user_id:  # a person with no login has no bell to ring
        notify_user(db, req.user_id, "Leave cancelled by HR", f"{user.name} cancelled your {label} {req.request_no}." + (f" Reason: {note}" if note else ""), NOTIFY_TYPE, ENTITY, req.id)
    db.commit()
    db.refresh(req)
    return _request_responses(db, [req], user)[0]
