"""HR & Administration — joiner / mover / leaver events, checklist items and templates.

Owner: Agent B. HR-management endpoints use `Depends(require_hr)`;
self-service endpoints use `Depends(get_current_user)` (see
app/modules/hr/services/access.py). Checklist item owners who don't have
the hr app (IT, store, the new manager…) can still see the event they have
a task on and mark their own items done. Business logic lives in
app/modules/hr/services/lifecycle.py."""
from app.core.like import like_escape
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select, true
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.db.session import get_db
from app.modules.hr.models.employee_profile import HrEmployeeProfile, EMPLOYMENT_TYPES, PII_FIELDS
from app.modules.hr.models.lifecycle import (
    HrChecklistItem, HrChecklistTemplate, HrLifecycleEvent,
    LIFECYCLE_EVENT_TYPES, LIFECYCLE_STATUSES, EXIT_TYPES, CHECKLIST_CATEGORIES, CHECKLIST_ITEM_STATUSES,
)
from app.modules.hr.models.masters import HrDesignation, HrGrade
from app.modules.hr.schemas.checklist_template import (
    HrChecklistTemplateCreate, HrChecklistTemplateUpdate, HrChecklistTemplateResponse,
)
from app.modules.hr.schemas.lifecycle import (
    HrChecklistItemCreate, HrChecklistItemUpdate, HrChecklistItemResponse, HrChecklistTaskResponse,
    HrLifecycleEventCreate, HrLifecycleEventUpdate, HrLifecycleEventCancelPayload,
    HrLifecycleEventLinkUserPayload, HrLifecycleEventCompletePayload, HrLifecycleEventResponse,
)
from app.modules.hr.services import lifecycle as svc
from app.core.data_scope import apply_scope, ensure_in_scope
from app.core.permission_registry import can_feature
from app.core.permissions import ensure_can_delete, require_feature_action
from app.modules.hr.services import approvals as _hr_scope  # noqa: F401 — registers HR data-scope tables
from app.modules.hr.services.access import is_hr_for, require_hr_tab, require_me_view
from app.modules.hr.services.access import require_hr as require_hr_app
from app.modules.hr.services.exit_guard import is_exited
from app.modules.hr.services.workforce_rules import FORM_WORKER_TYPES
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department

router = APIRouter(prefix="/hr/lifecycle", tags=["HR"])

# HR-team gate for this file: hr app + Permission Matrix › HR › lifecycle.
require_hr = require_hr_tab("lifecycle")
require_hr_create = require_hr_tab("lifecycle", "create")
# edit = change / cancel / link a user / add or remove checklist lines (a line
# is part of the event, so removing one is an edit of the event, not a delete).
require_hr_edit = require_hr_tab("lifecycle", "edit")
# Lifecycle › Manage checklist items feature (core/features/hr.py)
require_checklist_edit = require_feature_action("hr", "lifecycle", "checklist", "edit")
OWNER_RULE_KEY = "hr:lifecycle.checklist"  # "Assign to" rule for the checklist task owner picker
# Completing an event applies it (promotion, transfer, exit …) — the sign-off.
require_hr_approve = require_hr_tab("lifecycle", "approve")
# Read-only per-employee history, also shown on Employees › profile › Lifecycle.
require_hr_lifecycle_read = require_hr_tab(("lifecycle", "employees"))
# Checklist templates are maintained on HR › Masters; Lifecycle forms read them.
require_hr_templates = require_hr_tab("masters")
require_hr_templates_create = require_hr_tab("masters", "create")
require_hr_templates_edit = require_hr_tab("masters", "edit")
require_hr_templates_read = require_hr_tab(("masters", "lifecycle"))

OPEN_STATUSES = ("draft", "in_progress")
CATEGORY_LABELS = {"hr": "HR", "it": "IT", "admin": "Admin", "finance": "Finance", "manager": "Manager", "store": "Store"}


# ── Helpers ─────────────────────────────────────────────────────────────

def _ensure_onboarding_profile(db: Session, target: User, actor: User) -> None:
    """A joiner gets an 'onboarding' HR profile as soon as the joining is
    raised for (or linked to) their portal user, so HR screens show them as
    onboarding instead of 'No HR profile'. org_fields_locked stays False
    until the joining completes, so Azure sync keeps owning their org fields."""
    if svc.get_profile(db, target.id) is not None:
        return
    from app.modules.hr.services.employees import prefill_new_profile

    profile = HrEmployeeProfile(
        user_id=target.id, employment_status="onboarding", org_fields_locked=False,
        created_by_id=actor.id, updated_by_id=actor.id,
    )
    prefill_new_profile(db, target, profile)
    db.add(profile)
    db.flush()


# Profile fields HR fills in by hand; prefill_new_profile never sets these.
_HR_ENTERED_FIELDS = (
    "employee_code", "grade_id", "shift_id", "employment_type", "probation_end_date", "confirmation_date",
    "work_location", "notes", *PII_FIELDS,
)


def _onboarding_profile_has_hr_data(db: Session, profile: HrEmployeeProfile, target: User | None) -> bool:
    """True when HR has put anything into an 'onboarding' profile beyond what
    `_ensure_onboarding_profile` seeded: a hand-entered field, an org field
    that differs from the prefill, or an edit by someone other than whoever
    created it."""
    if any(getattr(profile, f) not in (None, "") for f in _HR_ENTERED_FIELDS):
        return True
    if target is not None:
        from app.modules.hr.services.employees import prefill_new_profile

        seed = HrEmployeeProfile(user_id=target.id)
        prefill_new_profile(db, target, seed)
        if any(getattr(profile, f) != getattr(seed, f) for f in ("department_id", "designation_id", "branch_id")):
            return True
    if profile.updated_by_id and profile.updated_by_id != profile.created_by_id:
        return True
    return False


def _resolve_subject(db: Session, profile_id: int | None, user_id: int | None) -> tuple[User | None, HrEmployeeProfile | None]:
    """The person an event is raised for: an HR employee record (profile_id),
    an account holder (user_id), or both. Returns (account or None, record or None)."""
    profile: HrEmployeeProfile | None = None
    if profile_id:
        profile = db.get(HrEmployeeProfile, profile_id)
        if profile is None:
            raise HTTPException(status_code=400, detail=f"HR employee record #{profile_id} doesn't exist — it may have been deleted. Pick the employee from the list again.")
        if user_id and profile.user_id != user_id:
            raise HTTPException(status_code=400, detail="The picked employee record and portal account don't belong to the same person. Pick the employee from the list again.")
        user_id = profile.user_id
    subject: User | None = None
    if user_id:
        subject = db.get(User, user_id)
        if not subject:
            raise HTTPException(status_code=400, detail=f"User #{user_id} doesn't exist. Pick the employee from the list again.")
        if profile is None:
            profile = svc.get_profile(db, subject.id)
    return subject, profile


def _get_event(db: Session, event_id: int, user: User | None = None) -> HrLifecycleEvent:
    ev = db.get(HrLifecycleEvent, event_id)
    if not ev:
        raise HTTPException(status_code=404, detail=f"Lifecycle event #{event_id} doesn't exist — it may have been removed. Go back to HR > Lifecycle and open it from the list.")
    if user is not None:
        ensure_in_scope(db, user, ev)  # HR data access (Organization › Role & Permissions)
    return ev


def _ensure_not_own(ev: HrLifecycleEvent, user: User, what: str) -> None:
    """Nobody changes a lifecycle event about themselves (same rule as raising,
    completing or linking one) — e.g. withdrawing their own exit or editing
    their own pending promotion."""
    if ev.user_id and ev.user_id == user.id:
        raise HTTPException(status_code=403, detail=f"{ev.event_no} is about you, so you can't {what} it. Ask another HR user to do it.")


def _ensure_open(ev: HrLifecycleEvent, what: str = "changed") -> None:
    if ev.status not in OPEN_STATUSES:
        raise HTTPException(
            status_code=409,
            detail=f"{ev.event_no} is {ev.status}, so it can't be {what}. Raise a new lifecycle event if something else needs to change.",
        )


def _check_worker_type(value: str | None) -> None:
    if value and value not in FORM_WORKER_TYPES:
        raise HTTPException(status_code=400, detail=f"Worker category '{value}' isn't offered. Pick one of: {', '.join(FORM_WORKER_TYPES.values())}.")


def _validate_choice(value: str | None, allowed, field: str) -> None:
    if value is not None and value not in allowed:
        raise HTTPException(status_code=400, detail=f"'{value}' isn't a valid {field}. Use one of: {', '.join(allowed)}.")


def _is_owner_of_any(db: Session, ev: HrLifecycleEvent, user: User) -> bool:
    return any(i.owner_user_id == user.id for i in ev.items)


def _item_response(item: HrChecklistItem, names: dict[int, str], user: User, hr: bool, event_open: bool) -> HrChecklistItemResponse:
    resp = HrChecklistItemResponse.model_validate(item)
    resp.owner_name = names.get(item.owner_user_id) if item.owner_user_id else None
    resp.done_by_name = names.get(item.done_by_id) if item.done_by_id else None
    # The checklist is HR's alone (owner, 2026-12-10): only HR ticks it, nobody else owns a line.
    resp.can_edit = event_open and hr
    return resp


def _lookup_names(db: Session, events: list[HrLifecycleEvent]) -> dict[str, dict[int, str]]:
    user_ids, dept_ids, branch_ids, desig_ids, grade_ids = set(), set(), set(), set(), set()
    for e in events:
        user_ids |= {e.user_id, e.from_manager_id, e.to_manager_id, e.handover_to_id, e.created_by_id, e.completed_by_id}
        dept_ids |= {e.from_department_id, e.to_department_id}
        branch_ids |= {e.from_branch_id, e.to_branch_id}
        desig_ids |= {e.from_designation_id, e.to_designation_id}
        grade_ids |= {e.from_grade_id, e.to_grade_id}
    for s in (user_ids, dept_ids, branch_ids, desig_ids, grade_ids):
        s.discard(None)
    users = {u.id: u for u in db.query(User).filter(User.id.in_(user_ids)).all()} if user_ids else {}
    return {
        "users": {i: (u.name or u.email) for i, u in users.items()},
        "emails": {i: u.email for i, u in users.items()},
        "depts": {d.id: d.name for d in db.query(Department).filter(Department.id.in_(dept_ids)).all()} if dept_ids else {},
        "branches": {b.id: b.name for b in db.query(Branch).filter(Branch.id.in_(branch_ids)).all()} if branch_ids else {},
        "desigs": {d.id: d.name for d in db.query(HrDesignation).filter(HrDesignation.id.in_(desig_ids)).all()} if desig_ids else {},
        "grades": {g.id: f"{g.code} — {g.name}" for g in db.query(HrGrade).filter(HrGrade.id.in_(grade_ids)).all()} if grade_ids else {},
        "codes": dict(db.query(HrEmployeeProfile.user_id, HrEmployeeProfile.employee_code).filter(
            HrEmployeeProfile.user_id.in_({e.user_id for e in events if e.user_id})).all()) if any(e.user_id for e in events) else {},
        "profiles": {p.id: p for p in db.query(HrEmployeeProfile).filter(
            HrEmployeeProfile.id.in_({e.profile_id for e in events if e.profile_id})).all()} if any(e.profile_id for e in events) else {},
    }


def _event_response(db: Session, ev: HrLifecycleEvent, user: User, *, with_items: bool, names: dict | None = None) -> HrLifecycleEventResponse:
    names = names or _lookup_names(db, [ev])
    hr = is_hr_for(user, "lifecycle")
    resp = HrLifecycleEventResponse.model_validate(ev)
    u, n = names["users"], names
    resp.user_name = u.get(ev.user_id)
    resp.user_email = n["emails"].get(ev.user_id)
    prof = n.get("profiles", {}).get(ev.profile_id) if ev.profile_id else None
    resp.subject_name = resp.user_name or (prof.full_name if prof else None) or ev.candidate_name or ev.candidate_email
    resp.subject_email = resp.user_email or (ev.candidate_email if not prof else None)
    resp.employee_code = (prof.employee_code if prof else None) or n["codes"].get(ev.user_id)
    resp.has_login = bool(ev.user_id or (prof is not None and prof.user_id))
    resp.from_department_name = n["depts"].get(ev.from_department_id)
    resp.to_department_name = n["depts"].get(ev.to_department_id)
    resp.from_branch_name = n["branches"].get(ev.from_branch_id)
    resp.to_branch_name = n["branches"].get(ev.to_branch_id)
    resp.from_designation_name = n["desigs"].get(ev.from_designation_id)
    resp.to_designation_name = n["desigs"].get(ev.to_designation_id)
    resp.from_grade_name = n["grades"].get(ev.from_grade_id)
    resp.to_grade_name = n["grades"].get(ev.to_grade_id)
    resp.from_manager_name = u.get(ev.from_manager_id)
    resp.to_manager_name = u.get(ev.to_manager_id)
    resp.handover_to_name = u.get(ev.handover_to_id)
    resp.created_by_name = u.get(ev.created_by_id)
    resp.completed_by_name = u.get(ev.completed_by_id)
    resp.items_total = len(ev.items)
    resp.items_pending = sum(1 for i in ev.items if i.status == "pending")
    if with_items:
        item_user_ids = {i.owner_user_id for i in ev.items} | {i.done_by_id for i in ev.items}
        item_user_ids.discard(None)
        item_names = {x.id: (x.name or x.email) for x in db.query(User).filter(User.id.in_(item_user_ids)).all()} if item_user_ids else {}
        event_open = ev.status in OPEN_STATUSES
        item_hr = hr and can_feature(user, "hr", "lifecycle", "checklist", "edit")
        resp.items = [_item_response(i, item_names, user, item_hr, event_open) for i in ev.items]
    resp.is_hr_view = hr
    if not hr:
        # Task owners outside HR see the checklist, not the HR case notes.
        resp.exit_reason = None
        resp.remarks = None
        resp.completion_summary = None
        resp.cancelled_reason = None
        resp.notice_period_days = None
        resp.resignation_date = None
    return resp


# ── Meta / lookups ──────────────────────────────────────────────────────

def _meta_employees(db: Session, viewer: User, include_profile_id: int | None, include_user_id: int | None) -> list[dict]:
    """HR employee records the lifecycle picker offers: everyone not exited —
    account holders and people without a login — within the viewer's HR data
    access, plus the include_* record (an exited employee being rehired)."""
    P = HrEmployeeProfile
    u_expr = _hr_scope.employee_scope_filter(db, viewer)
    w_expr = _hr_scope.worker_scope_filter(db, viewer)
    in_scope = or_(
        and_(P.user_id.isnot(None), P.user_id.in_(select(User.id).where(u_expr)) if u_expr is not None else true()),
        and_(P.user_id.is_(None), w_expr if w_expr is not None else true()),
    )
    extras = [P.id == include_profile_id] if include_profile_id else []
    if include_user_id:
        extras.append(P.user_id == include_user_id)
    cond = and_(P.employment_status != "exited", in_scope)
    rows = (
        db.query(P, User).outerjoin(User, User.id == P.user_id)
        .filter(or_(cond, *extras) if extras else cond).all()
    )
    dept_ids = {p.department_id for p, _ in rows if p.department_id}
    branch_ids = {p.branch_id for p, _ in rows if p.branch_id}
    depts = {d.id: d.name for d in db.query(Department).filter(Department.id.in_(dept_ids)).all()} if dept_ids else {}
    branches = {b.id: b.name for b in db.query(Branch).filter(Branch.id.in_(branch_ids)).all()} if branch_ids else {}
    out = []
    for p, u in rows:
        name = (u.name or u.email) if u is not None else (p.full_name or (f"Employee {p.employee_code}" if p.employee_code else f"Employee record #{p.id}"))
        out.append({
            "profile_id": p.id, "user_id": p.user_id, "name": name, "employee_code": p.employee_code,
            "department": depts.get(p.department_id), "branch": branches.get(p.branch_id),
            "has_login": p.user_id is not None, "employment_status": p.employment_status,
        })
    out.sort(key=lambda e: ((e["name"] or "").lower(), e["employee_code"] or ""))
    return out


@router.get("/meta")
async def lifecycle_meta(
    include_user_id: int | None = None,
    include_profile_id: int | None = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_app),  # also used by Masters › Checklist Templates
):
    """Enumerations plus the lookup lists the lifecycle forms need.
    `employees` = the HR employee records an event can be raised for (also
    people without a portal login). `users` = active portal accounts, for
    managers, handover people and checklist owners. `include_user_id` /
    `include_profile_id` add one more (e.g. an exited employee being rehired)."""
    users = db.query(User).filter(User.is_active == True).order_by(User.name).all()  # noqa: E712
    if include_user_id and all(u.id != include_user_id for u in users):
        extra = db.get(User, include_user_id)
        if extra:
            users.append(extra)
    codes = dict(db.query(HrEmployeeProfile.user_id, HrEmployeeProfile.employee_code).filter(
        HrEmployeeProfile.user_id.in_([u.id for u in users]), HrEmployeeProfile.employee_code.isnot(None)).all()) if users else {}
    return {
        "event_types": [{"value": t, "label": svc.EVENT_TYPE_LABELS[t]} for t in LIFECYCLE_EVENT_TYPES],
        "statuses": list(LIFECYCLE_STATUSES),
        "exit_types": list(EXIT_TYPES),
        "employment_types": list(EMPLOYMENT_TYPES),
        "worker_types": [{"value": k, "label": v} for k, v in FORM_WORKER_TYPES.items()],
        "categories": [{"value": c, "label": CATEGORY_LABELS.get(c, c)} for c in CHECKLIST_CATEGORIES],
        "item_statuses": list(CHECKLIST_ITEM_STATUSES),
        "head_flags": [{"value": f, "label": svc.ROLE_FLAG_LABELS[f]} for f in svc.HEAD_FLAGS],
        "departments": [{"id": d.id, "name": d.name, "code": d.code} for d in db.query(Department).order_by(Department.name).all()],
        "branches": [{"id": b.id, "name": b.name, "code": b.code} for b in db.query(Branch).order_by(Branch.name).all()],
        "designations": [
            {"id": d.id, "name": d.name, "code": d.code}
            for d in db.query(HrDesignation).filter(HrDesignation.is_active == True).order_by(HrDesignation.name).all()  # noqa: E712
        ],
        "grades": [
            {"id": g.id, "name": g.name, "code": g.code, "level": g.level}
            for g in db.query(HrGrade).filter(HrGrade.is_active == True).order_by(HrGrade.level, HrGrade.code).all()  # noqa: E712
        ],
        "users": [
            {"id": u.id, "name": u.name, "email": u.email, "designation": u.designation, "department": u.department,
             "employee_code": codes.get(u.id)}
            for u in users
        ],
        "employees": _meta_employees(db, _user, include_profile_id, include_user_id),
    }


# ── My checklist tasks (any logged-in user) ────────────────────────────

@router.get("/my-tasks", response_model=list[HrChecklistTaskResponse])
async def my_checklist_tasks(
    status_filter: str | None = Query("pending", alias="status"),
    db: Session = Depends(get_db),
    user: User = Depends(require_me_view),
):
    """Checklist items assigned to me on open lifecycle events. The checklist is HR's alone since
    2026-12-10 (owner), so nobody outside HR has checklist tasks any more: always empty."""
    return []
    q = (
        db.query(HrChecklistItem, HrLifecycleEvent)
        .join(HrLifecycleEvent, HrLifecycleEvent.id == HrChecklistItem.event_id)
        .filter(HrChecklistItem.owner_user_id == user.id, HrLifecycleEvent.status.in_(OPEN_STATUSES))
    )
    if status_filter:
        _validate_choice(status_filter, CHECKLIST_ITEM_STATUSES, "item status")
        q = q.filter(HrChecklistItem.status == status_filter)
    rows = q.order_by(HrLifecycleEvent.id.desc(), HrChecklistItem.sort_order).all()
    out = []
    for item, ev in rows:
        r = HrChecklistTaskResponse.model_validate(item)
        r.owner_name = user.name
        r.can_edit = True
        r.event_no, r.event_type, r.event_status = ev.event_no, ev.event_type, ev.status
        r.subject_name = svc.subject_name(db, ev)
        out.append(r)
    return out


# ── Events ──────────────────────────────────────────────────────────────

def _event_day():
    """The day an event belongs to for the year filter: the last working day (exit), else the
    effective date (joining date, confirmation date, move date), else the day it was raised."""
    return func.coalesce(HrLifecycleEvent.last_working_day, HrLifecycleEvent.effective_date, func.date(HrLifecycleEvent.created_at))


def _in_year(query, year: int | None):
    if not year:
        return query
    if year < 2000 or year > 2100:
        raise HTTPException(status_code=400, detail=f"Year {year} isn't valid. Pick a year from the list.")
    return query.filter(_event_day() >= date(year, 1, 1), _event_day() <= date(year, 12, 31))


@router.get("/events/counts")
async def lifecycle_counts(year: int | None = Query(None), db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    """Card numbers: per type, events of the year (all statuses) and the ones still open;
    plus who is on probation (waiting for confirmation) and the years that have events."""
    base = lambda cols: apply_scope(db.query(*cols), _user, HrLifecycleEvent)  # noqa: E731
    by_type = dict(base((HrLifecycleEvent.event_type, func.count())).filter(HrLifecycleEvent.status.in_(OPEN_STATUSES)).group_by(HrLifecycleEvent.event_type).all())
    year_by_type = dict(_in_year(base((HrLifecycleEvent.event_type, func.count())), year)
                        .filter(HrLifecycleEvent.status != "cancelled").group_by(HrLifecycleEvent.event_type).all())
    by_status = dict(_in_year(base((HrLifecycleEvent.status, func.count())), year).group_by(HrLifecycleEvent.status).all())
    years = sorted({int(str(d)[:4]) for (d,) in base((_event_day(),)).distinct().all() if d}, reverse=True)
    probation = svc.probation_overview(db, _user)
    return {
        "open_by_type": {t: by_type.get(t, 0) for t in LIFECYCLE_EVENT_TYPES},
        "year_by_type": {t: year_by_type.get(t, 0) for t in LIFECYCLE_EVENT_TYPES},
        "by_status": {s: by_status.get(s, 0) for s in LIFECYCLE_STATUSES},
        "total": sum(by_status.values()),
        "year": year,
        "years": years,
        "on_probation": probation["on_probation"],
        "probation_due_soon": probation["due_soon"],
    }


@router.get("/events/probation")
async def probation_list(db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    """Everyone on probation (waiting for confirmation), earliest end date first."""
    return svc.probation_overview(db, _user)["people"]


@router.get("/events", response_model=list[HrLifecycleEventResponse])
async def list_events(
    event_type: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    user_id: int | None = None,
    profile_id: int | None = None,
    q: str | None = None,
    open_only: bool = False,
    year: int | None = Query(None, description="Events of this year (by last working day / effective date / raised date)"),
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(require_hr),
):
    _validate_choice(event_type, LIFECYCLE_EVENT_TYPES, "event type")
    _validate_choice(status_filter, LIFECYCLE_STATUSES, "status")
    query = apply_scope(db.query(HrLifecycleEvent), user, HrLifecycleEvent)
    if event_type:
        query = query.filter(HrLifecycleEvent.event_type == event_type)
    if status_filter:
        query = query.filter(HrLifecycleEvent.status == status_filter)
    elif open_only:
        query = query.filter(HrLifecycleEvent.status.in_(OPEN_STATUSES))
    query = _in_year(query, year)
    if user_id:
        query = query.filter(HrLifecycleEvent.user_id == user_id)
    if profile_id:
        query = query.filter(HrLifecycleEvent.profile_id == profile_id)
    if q and q.strip():
        like = f"%{like_escape(q.strip().lower())}%"
        matching_users = db.query(User.id).filter(or_(func.lower(User.name).like(like, escape="\\"), func.lower(User.email).like(like, escape="\\")))
        # Name of a record without a login, or the Work ID (WF-00001) of anyone.
        matching_profiles = select(HrEmployeeProfile.id).where(or_(
            func.lower(HrEmployeeProfile.full_name).like(like, escape="\\"),
            func.lower(HrEmployeeProfile.employee_code).like(like, escape="\\"),
        ))
        coded_users = select(HrEmployeeProfile.user_id).where(
            HrEmployeeProfile.user_id.isnot(None), func.lower(HrEmployeeProfile.employee_code).like(like, escape="\\"))
        query = query.filter(or_(
            func.lower(HrLifecycleEvent.event_no).like(like, escape="\\"),
            func.lower(HrLifecycleEvent.candidate_name).like(like, escape="\\"),
            func.lower(HrLifecycleEvent.candidate_email).like(like, escape="\\"),
            HrLifecycleEvent.user_id.in_(matching_users),
            HrLifecycleEvent.user_id.in_(coded_users),
            HrLifecycleEvent.profile_id.in_(matching_profiles),
        ))
    events = query.order_by(HrLifecycleEvent.created_at.desc(), HrLifecycleEvent.id.desc()).limit(limit).all()
    names = _lookup_names(db, events) if events else None
    return [_event_response(db, e, user, with_items=False, names=names) for e in events]


@router.get("/users/{user_id}/events", response_model=list[HrLifecycleEventResponse])
async def list_user_events(user_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr_lifecycle_read)):
    """Lifecycle history of one employee (employee detail > Lifecycle tab)."""
    events = (
        apply_scope(db.query(HrLifecycleEvent), user, HrLifecycleEvent).filter(HrLifecycleEvent.user_id == user_id)
        .order_by(HrLifecycleEvent.created_at.desc(), HrLifecycleEvent.id.desc()).all()
    )
    names = _lookup_names(db, events) if events else None
    return [_event_response(db, e, user, with_items=False, names=names) for e in events]


@router.post("/events", response_model=HrLifecycleEventResponse)
async def create_event(payload: HrLifecycleEventCreate, db: Session = Depends(get_db), user: User = Depends(require_hr_create)):
    _validate_choice(payload.event_type, LIFECYCLE_EVENT_TYPES, "event type")
    _validate_choice(payload.exit_type, EXIT_TYPES, "exit type")
    if payload.status not in (None, "draft", "in_progress"):
        raise HTTPException(status_code=400, detail="A new lifecycle event can only start as 'draft' or 'in_progress'.")

    subject, subject_profile = _resolve_subject(db, payload.profile_id, payload.user_id)
    if subject_profile is not None and subject is None:
        # A person without a portal login (factory, housekeeping, contract staff).
        _hr_scope.ensure_worker_in_scope(db, user, subject_profile)
    if subject:
        if subject.id == user.id:
            raise HTTPException(status_code=403, detail="You can't raise a lifecycle event about yourself. Ask another HR user to raise it.")
        # HR data access: the creator becomes an owner of the event (created_by_id),
        # so without this an HR user could raise — and later complete — an exit
        # or transfer for an employee outside their scope.
        _hr_scope.ensure_employee_in_scope(db, user, subject)
    worker = subject_profile if subject is None else None
    if payload.event_type == "joining":
        if not subject and not worker and not (payload.candidate_name or "").strip():
            raise HTTPException(status_code=400, detail="Enter the new joiner's name, or pick their HR employee record.")
        _check_worker_type(payload.worker_type)
        if not subject and not worker and not payload.worker_type:
            raise HTTPException(status_code=400, detail="Pick the new joiner's worker category (office staff, factory / workshop, housekeeping, pantry or other).")
        if worker is not None and worker.employment_status not in ("onboarding", "exited"):
            raise HTTPException(status_code=409, detail=f"{svc.profile_label(db, worker)} is already an employee. Use a transfer or promotion event instead of a joining.")
        if subject and svc.get_profile(db, subject.id) and svc.get_profile(db, subject.id).employment_status not in ("onboarding", "exited"):
            raise HTTPException(status_code=409, detail=f"{svc.user_label(subject)} is already an employee. Use a transfer or promotion event instead of a joining.")
        if subject and svc.get_profile(db, subject.id) is None:
            # Joining creates an HR record; a Microsoft account is never made one (owner, 2026-12-04).
            raise HTTPException(status_code=400, detail="Raise the joining for the new joiner's name, or pick their HR employee record. "
                                                        "A portal (Microsoft) account is not made an HR employee.")
        if subject:
            svc.ensure_joining_can_activate(subject, svc.get_profile(db, subject.id))
    else:
        if not subject and not worker:
            raise HTTPException(status_code=400, detail=f"Pick the employee this {svc.EVENT_TYPE_LABELS[payload.event_type].lower()} is for.")
        who = svc.user_label(subject) if subject else svc.profile_label(db, worker)
        if (subject and is_exited(db, subject.id)) or (worker is not None and worker.employment_status == "exited"):
            raise HTTPException(status_code=409, detail=f"{who} has already exited. To bring them back, raise a joining event (rehire).")
        same_person = (HrLifecycleEvent.user_id == subject.id) if subject else (HrLifecycleEvent.profile_id == worker.id)
        dup = db.query(HrLifecycleEvent).filter(
            same_person, HrLifecycleEvent.event_type == payload.event_type,
            HrLifecycleEvent.status.in_(OPEN_STATUSES + ("scheduled",)),
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail=f"{who} already has an open {payload.event_type} event ({dup.event_no}). Finish or cancel that one first.")
    if payload.event_type == "exit" and not payload.last_working_day and not payload.effective_date:
        raise HTTPException(status_code=400, detail="Enter the last working day for the exit.")
    if payload.resignation_date and payload.last_working_day and payload.last_working_day < payload.resignation_date:
        raise HTTPException(status_code=400, detail="The last working day can't be before the resignation date. Check both dates.")
    svc.validate_refs(db, department_id=payload.to_department_id, branch_id=payload.to_branch_id,
                      designation_id=payload.to_designation_id, grade_id=payload.to_grade_id,
                      manager_id=payload.to_manager_id, subject_user_id=subject.id if subject else None, actor=user)
    svc.validate_department_plant(db, payload.to_department_id, payload.to_branch_id, subject_profile, subject)
    if payload.handover_to_id:
        if subject and payload.handover_to_id == subject.id:
            raise HTTPException(status_code=400, detail="The handover person can't be the employee themself. Pick their successor or manager.")
        svc.ensure_not_self_handover(user, payload.handover_to_id)
        svc.load_active_user(db, payload.handover_to_id, "handover person")

    ev = HrLifecycleEvent(
        event_no=svc.next_event_no(db),
        event_type=payload.event_type,
        user_id=subject.id if subject else None,
        profile_id=subject_profile.id if subject_profile else None,
        candidate_name=(payload.candidate_name or "").strip() or (subject.name if subject else None) or (worker.full_name if worker else None),
        candidate_email=(payload.candidate_email or "").strip().lower() or (subject.email if subject else None),
        worker_type=payload.worker_type if payload.event_type == "joining" and not subject and not worker else None,
        status=payload.status or "in_progress",
        effective_date=payload.effective_date or (payload.last_working_day if payload.event_type == "exit" else None),
        to_department_id=payload.to_department_id, to_branch_id=payload.to_branch_id,
        to_designation_id=payload.to_designation_id, to_grade_id=payload.to_grade_id, to_manager_id=payload.to_manager_id,
        resignation_date=payload.resignation_date, last_working_day=payload.last_working_day,
        exit_type=payload.exit_type, exit_reason=payload.exit_reason, notice_period_days=payload.notice_period_days,
        handover_to_id=payload.handover_to_id, remarks=payload.remarks,
        created_by_id=user.id,
    )
    if subject:
        svc.snapshot_from_fields(db, ev, subject)
    elif worker is not None:
        svc.snapshot_from_profile(ev, worker)
    db.add(ev)
    items = svc.seed_checklist(db, ev)
    db.flush()
    if payload.event_type == "exit" and subject_profile is not None:
        # Serving notice from here on — HR screens show it, P2P etc. don't care.
        if subject_profile.employment_status == "active":
            subject_profile.employment_status = "notice"
            subject_profile.updated_by_id = user.id
    if payload.event_type == "joining" and subject:
        _ensure_onboarding_profile(db, subject, user)
        ev.profile_id = ev.profile_id or (svc.get_profile(db, subject.id).id if svc.get_profile(db, subject.id) else None)
    if ev.status == "in_progress":
        svc.notify_item_owners(db, ev, items, user.id)
    db.commit()
    db.refresh(ev)
    return _event_response(db, ev, user, with_items=True)


@router.get("/events/{event_id}", response_model=HrLifecycleEventResponse)
async def get_event(event_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ev = _get_event(db, event_id)
    if is_hr_for(user, ("lifecycle", "employees")) and not _is_owner_of_any(db, ev, user):
        ensure_in_scope(db, user, ev)
    if not is_hr_for(user, ("lifecycle", "employees")) and not _is_owner_of_any(db, ev, user):
        raise HTTPException(
            status_code=403,
            detail="You can only open lifecycle events you have a checklist task on. HR & Administration access is needed to see the rest.",
        )
    return _event_response(db, ev, user, with_items=True)


@router.patch("/events/{event_id}", response_model=HrLifecycleEventResponse)
async def update_event(event_id: int, payload: HrLifecycleEventUpdate, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    ev = _get_event(db, event_id, user)
    _ensure_not_own(ev, user, "edit")
    _ensure_open(ev, "edited")
    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"] not in ("draft", "in_progress"):
        raise HTTPException(status_code=400, detail="Here the status can only move between 'draft' and 'in_progress'. Use Complete or Cancel for the rest.")
    _validate_choice(updates.get("exit_type"), EXIT_TYPES, "exit type")
    if "worker_type" in updates:
        _check_worker_type(updates["worker_type"])
        if ev.event_type != "joining" or ev.profile_id or ev.user_id:
            updates.pop("worker_type")  # only a joining raised for a name carries it; a record keeps its own category
        elif not updates["worker_type"]:
            raise HTTPException(status_code=400, detail="Pick the new joiner's worker category (office staff, factory / workshop, housekeeping, pantry or other).")
    svc.validate_refs(db, department_id=updates.get("to_department_id"), branch_id=updates.get("to_branch_id"),
                      designation_id=updates.get("to_designation_id"), grade_id=updates.get("to_grade_id"),
                      manager_id=updates.get("to_manager_id"), subject_user_id=ev.user_id, actor=user)
    if "to_department_id" in updates or "to_branch_id" in updates:
        svc.validate_department_plant(db, updates.get("to_department_id", ev.to_department_id), updates.get("to_branch_id", ev.to_branch_id),
                                      svc.event_profile(db, ev), db.get(User, ev.user_id) if ev.user_id else None)
    if updates.get("handover_to_id"):
        if updates["handover_to_id"] == ev.user_id:
            raise HTTPException(status_code=400, detail="The handover person can't be the employee themself. Pick their successor or manager.")
        svc.ensure_not_self_handover(user, updates["handover_to_id"])
        svc.load_active_user(db, updates["handover_to_id"], "handover person")
    rd = updates.get("resignation_date", ev.resignation_date)
    lwd = updates.get("last_working_day", ev.last_working_day)
    if rd and lwd and lwd < rd:
        raise HTTPException(status_code=400, detail="The last working day can't be before the resignation date. Check both dates.")
    if "candidate_email" in updates and updates["candidate_email"]:
        updates["candidate_email"] = updates["candidate_email"].strip().lower()
    was_draft = ev.status == "draft"
    for k, v in updates.items():
        setattr(ev, k, v)
    if ev.event_type == "exit" and "last_working_day" in updates and updates["last_working_day"]:
        ev.effective_date = updates["last_working_day"]
    if was_draft and ev.status == "in_progress":
        svc.notify_item_owners(db, ev, list(ev.items), user.id)
    db.commit()
    db.refresh(ev)
    return _event_response(db, ev, user, with_items=True)


@router.post("/events/{event_id}/cancel", response_model=HrLifecycleEventResponse)
async def cancel_event(event_id: int, payload: HrLifecycleEventCancelPayload, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    ev = _get_event(db, event_id, user)
    _ensure_not_own(ev, user, "cancel")
    if ev.status != "scheduled":  # a scheduled (future-dated) move can be withdrawn before its date
        _ensure_open(ev, "cancelled")
    ev.status = "cancelled"
    ev.cancelled_reason = payload.reason.strip()
    restored = ""
    if ev.event_type == "exit" and (ev.user_id or ev.profile_id):
        # Exit withdrawn — take them off notice again. Probation status is
        # its own field, so someone on probation stays on probation.
        profile = svc.event_profile(db, ev)
        if profile and profile.employment_status == "notice":
            profile.employment_status = "active"
            profile.updated_by_id = user.id
            restored = f"; employee status restored to '{profile.employment_status}'"
    if ev.event_type == "joining" and ev.user_id:
        # Joining withdrawn — drop the 'onboarding' profile it created, unless
        # another open joining needs it or HR already filled data into it.
        profile = svc.get_profile(db, ev.user_id)
        other_joining = db.query(HrLifecycleEvent.id).filter(
            HrLifecycleEvent.event_type == "joining", HrLifecycleEvent.user_id == ev.user_id,
            HrLifecycleEvent.status.in_(OPEN_STATUSES), HrLifecycleEvent.id != ev.id,
        ).first()
        if profile and profile.employment_status == "onboarding" and not other_joining:
            filled = _onboarding_profile_has_hr_data(db, profile, db.get(User, ev.user_id))
            if filled:
                note = (
                    f"Joining {ev.event_no} was cancelled; the onboarding HR profile was kept because it already has "
                    "data — edit or delete it in HR > Employees."
                )
                ev.remarks = f"{ev.remarks}\n{note}" if ev.remarks else note
                restored = "; onboarding HR profile kept (it has data)"
            else:
                if ev.profile_id == profile.id:
                    ev.profile_id = None
                db.delete(profile)
                restored = "; empty onboarding HR profile removed"
    record_audit(
        db, entity_type=svc.ENTITY_TYPE, entity_id=ev.id, action="cancelled", module_key=svc.MODULE_KEY,
        summary=f"{ev.event_no} cancelled by {svc.user_label(user)}: {ev.cancelled_reason}{restored}", user_id=user.id,
    )
    db.commit()
    db.refresh(ev)
    return _event_response(db, ev, user, with_items=True)


@router.post("/events/{event_id}/link-user", response_model=HrLifecycleEventResponse)
async def link_user(event_id: int, payload: HrLifecycleEventLinkUserPayload, db: Session = Depends(get_db), user: User = Depends(require_hr_edit)):
    """Retired (owner, 2026-12-04): joinings are not linked to Microsoft accounts. Completing a joining
    raised for a name creates the HR employee record."""
    raise HTTPException(status_code=410, detail="Joinings are no longer linked to portal (Microsoft) accounts. Complete the "
                                                "joining - it creates the HR employee record.")
    ev = _get_event(db, event_id, user)
    _ensure_open(ev, "linked")
    if ev.event_type != "joining":
        raise HTTPException(status_code=400, detail="Only a joining event can be linked to a portal user — other events are always raised for an existing employee.")
    if ev.profile_id and not ev.user_id:
        raise HTTPException(
            status_code=400,
            detail=(f"This joining is for the HR record of {svc.subject_name(db, ev)}, who has no portal login. Give them portal access "
                    "on their record in HR > Employees; the account links there."),
        )
    if payload.user_id:
        target = db.get(User, payload.user_id)
        if not target:
            raise HTTPException(status_code=400, detail=f"User #{payload.user_id} doesn't exist. Pick the portal user from the list again.")
    else:
        email = (payload.email or ev.candidate_email or "").strip().lower()
        if not email:
            raise HTTPException(status_code=400, detail="This joining has no candidate email to search by. Enter the joiner's work email, or pick the portal user directly.")
        target = db.query(User).filter(func.lower(User.email) == email).first()
        if not target:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"No portal user with the email {email} yet. The account appears once the joiner signs in with Microsoft "
                    "for the first time, or when an admin runs Users & Roles > Sync Azure Users. Try again after that."
                ),
            )
    if target.id == user.id:
        raise HTTPException(status_code=403, detail="You can't link yourself to a joining event. Ask another HR user.")
    _hr_scope.ensure_employee_in_scope(db, user, target)  # HR data access
    other = db.query(HrLifecycleEvent).filter(
        HrLifecycleEvent.event_type == "joining", HrLifecycleEvent.user_id == target.id,
        HrLifecycleEvent.status.in_(OPEN_STATUSES), HrLifecycleEvent.id != ev.id,
    ).first()
    if other:
        raise HTTPException(status_code=409, detail=f"{svc.user_label(target)} is already linked to open joining {other.event_no}. Cancel one of the two.")
    profile = svc.get_profile(db, target.id)
    if profile and profile.employment_status not in ("onboarding", "exited"):
        raise HTTPException(status_code=409, detail=f"{svc.user_label(target)} is already an employee ('{profile.employment_status}'). Check you picked the right person.")
    svc.ensure_joining_can_activate(target, profile)
    ev.user_id = target.id
    if not ev.candidate_name:
        ev.candidate_name = target.name
    ev.candidate_email = target.email.lower() if target.email else ev.candidate_email
    svc.snapshot_from_fields(db, ev, target)
    _ensure_onboarding_profile(db, target, user)
    linked = svc.get_profile(db, target.id)
    ev.profile_id = linked.id if linked else None
    record_audit(
        db, entity_type=svc.ENTITY_TYPE, entity_id=ev.id, action="linked", module_key=svc.MODULE_KEY,
        summary=f"{ev.event_no} linked to portal user {svc.user_label(target)} ({target.email})", user_id=user.id,
    )
    db.commit()
    db.refresh(ev)
    return _event_response(db, ev, user, with_items=True)


@router.get("/events/{event_id}/impact")
@router.get("/events/{event_id}/exit-impact")
async def event_impact(event_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    """Preview of everything a completion would have to reassign, cancel or
    block on — shown BEFORE the exit (or move) is completed."""
    ev = _get_event(db, event_id, _user)
    return svc.compute_impact(db, ev)


@router.post("/events/{event_id}/complete", response_model=HrLifecycleEventResponse)
async def complete_event(event_id: int, payload: HrLifecycleEventCompletePayload, db: Session = Depends(get_db), user: User = Depends(require_hr_approve)):
    ev = _get_event(db, event_id, user)
    try:
        svc.complete_event(db, ev, payload, user)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    db.refresh(ev)
    return _event_response(db, ev, user, with_items=True)


# ── Checklist items ─────────────────────────────────────────────────────

@router.post("/events/{event_id}/items", response_model=HrChecklistItemResponse)
async def add_item(event_id: int, payload: HrChecklistItemCreate, db: Session = Depends(get_db), user: User = Depends(require_checklist_edit)):
    ev = _get_event(db, event_id, user)
    _ensure_not_own(ev, user, "add checklist items to")
    _ensure_open(ev, "given new checklist items")
    _validate_choice(payload.category, CHECKLIST_CATEGORIES, "category")
    sort_order = payload.sort_order if payload.sort_order is not None else (max((i.sort_order for i in ev.items), default=0) + 10)
    item = HrChecklistItem(
        category=payload.category, title=payload.title.strip(), owner_user_id=None,  # HR-only checklist (owner, 2026-12-10)
        remarks=payload.remarks, sort_order=sort_order, status="pending",
    )
    ev.items.append(item)
    db.flush()
    db.commit()
    db.refresh(item)
    names = {x.id: (x.name or x.email) for x in db.query(User).filter(User.id.in_({item.owner_user_id} - {None})).all()} if item.owner_user_id else {}
    return _item_response(item, names, user, True, True)


@router.patch("/items/{item_id}", response_model=HrChecklistItemResponse)
async def update_item(item_id: int, payload: HrChecklistItemUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.get(HrChecklistItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Checklist item #{item_id} doesn't exist — it may have been removed. Reload the event.")
    ev = item.event
    _ensure_open(ev, "changed")
    hr = can_feature(user, "hr", "lifecycle", "checklist", "edit")  # HR managing the checklist
    updates = payload.model_dump(exclude_unset=True)
    updates.pop("owner_user_id", None)  # HR-only checklist (owner, 2026-12-10): lines have no owner
    if not hr:
        raise HTTPException(status_code=403, detail=(
            "The lifecycle checklist is handled by HR only. You need Edit on HR › Lifecycle › Checklist in "
            "Organization › Role & Permissions, or ask HR to update this step."))
    ensure_in_scope(db, user, ev)  # HR data access on the parent event
    if ev.user_id and ev.user_id == user.id and updates.get("status") in ("done", "not_applicable"):
        raise HTTPException(status_code=403, detail="You can't sign off checklist items on your own lifecycle event. Another HR user has to do it.")
    _validate_choice(updates.get("status"), CHECKLIST_ITEM_STATUSES, "item status")
    _validate_choice(updates.get("category"), CHECKLIST_CATEGORIES, "category")
    if updates.get("status") == "not_applicable" and not (updates.get("remarks") or item.remarks):
        raise HTTPException(status_code=400, detail="Say why this item doesn't apply — add a remark when marking it Not applicable.")
    if "title" in updates and updates["title"]:
        updates["title"] = updates["title"].strip()
    for k, v in updates.items():
        setattr(item, k, v)
    if "status" in updates:
        if item.status in ("done", "not_applicable"):
            item.done_by_id = user.id
            item.done_at = datetime.now(timezone.utc)
        else:
            item.done_by_id = None
            item.done_at = None
    db.commit()
    db.refresh(item)
    ids = {item.owner_user_id, item.done_by_id} - {None}
    names = {x.id: (x.name or x.email) for x in db.query(User).filter(User.id.in_(ids)).all()} if ids else {}
    return _item_response(item, names, user, hr, True)


@router.delete("/items/{item_id}")
async def delete_item(item_id: int, db: Session = Depends(get_db), _user: User = Depends(require_checklist_edit)):
    item = db.get(HrChecklistItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Checklist item #{item_id} doesn't exist — it may already have been removed. Reload the event.")
    ensure_in_scope(db, _user, item.event)  # HR data access on the parent event
    _ensure_not_own(item.event, _user, "remove checklist items from")
    _ensure_open(item.event, "changed")
    if item.status == "done":
        raise HTTPException(status_code=409, detail="This item is already done, so it stays on record. Mark it Not applicable instead if it was a mistake.")
    db.delete(item)
    db.commit()
    return {"message": "Checklist item removed"}


# ── Checklist templates (HR > Masters) ─────────────────────────────────

def _template_response(db: Session, t: HrChecklistTemplate) -> HrChecklistTemplateResponse:
    r = HrChecklistTemplateResponse.model_validate(t)
    if t.default_owner_user_id:
        owner = db.get(User, t.default_owner_user_id)
        r.default_owner_name = (owner.name or owner.email) if owner else None
    return r


@router.get("/templates", response_model=list[HrChecklistTemplateResponse])
async def list_templates(
    event_type: str | None = None,
    include_inactive: bool = True,
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_templates_read),
):
    _validate_choice(event_type, LIFECYCLE_EVENT_TYPES, "event type")
    q = db.query(HrChecklistTemplate)
    if event_type:
        q = q.filter(HrChecklistTemplate.event_type == event_type)
    if not include_inactive:
        q = q.filter(HrChecklistTemplate.is_active == True)  # noqa: E712
    rows = q.order_by(HrChecklistTemplate.event_type, HrChecklistTemplate.sort_order, HrChecklistTemplate.id).all()
    return [_template_response(db, t) for t in rows]


@router.post("/templates", response_model=HrChecklistTemplateResponse)
async def create_template(payload: HrChecklistTemplateCreate, db: Session = Depends(get_db), _user: User = Depends(require_hr_templates_create)):
    _validate_choice(payload.event_type, LIFECYCLE_EVENT_TYPES, "event type")
    _validate_choice(payload.category, CHECKLIST_CATEGORIES, "category")
    if payload.default_owner_user_id:
        svc.load_active_user(db, payload.default_owner_user_id, "default owner")
    title = payload.title.strip()
    dup = db.query(HrChecklistTemplate).filter(
        HrChecklistTemplate.event_type == payload.event_type, func.lower(HrChecklistTemplate.title) == title.lower(),
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"The {payload.event_type} checklist already has an item called '{dup.title}'. Edit that one instead.")
    sort_order = payload.sort_order
    if sort_order is None:
        sort_order = (db.query(func.max(HrChecklistTemplate.sort_order)).filter(HrChecklistTemplate.event_type == payload.event_type).scalar() or 0) + 10
    t = HrChecklistTemplate(
        event_type=payload.event_type, category=payload.category, title=title, description=payload.description,
        default_owner_user_id=payload.default_owner_user_id, sort_order=sort_order, is_active=payload.is_active,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return _template_response(db, t)


@router.patch("/templates/{template_id}", response_model=HrChecklistTemplateResponse)
async def update_template(template_id: int, payload: HrChecklistTemplateUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_templates_edit)):
    t = db.get(HrChecklistTemplate, template_id)
    if not t:
        raise HTTPException(status_code=404, detail=f"Checklist template #{template_id} doesn't exist — it may have been deleted. Reload the list.")
    updates = payload.model_dump(exclude_unset=True)
    _validate_choice(updates.get("event_type"), LIFECYCLE_EVENT_TYPES, "event type")
    _validate_choice(updates.get("category"), CHECKLIST_CATEGORIES, "category")
    if updates.get("default_owner_user_id"):
        svc.load_active_user(db, updates["default_owner_user_id"], "default owner")
    if "title" in updates and updates["title"]:
        updates["title"] = updates["title"].strip()
        dup = db.query(HrChecklistTemplate).filter(
            HrChecklistTemplate.event_type == updates.get("event_type", t.event_type),
            func.lower(HrChecklistTemplate.title) == updates["title"].lower(), HrChecklistTemplate.id != t.id,
        ).first()
        if dup:
            raise HTTPException(status_code=409, detail=f"Another item on that checklist is already called '{dup.title}'. Use a different title.")
    for k, v in updates.items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return _template_response(db, t)


@router.delete("/templates/{template_id}")
async def delete_template(template_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr_templates)):
    """Delete a template line. Checklist items already copied from it stay
    on their events (template_id is set to NULL)."""
    t = db.get(HrChecklistTemplate, template_id)
    if not t:
        raise HTTPException(status_code=404, detail=f"Checklist template #{template_id} doesn't exist — it may already have been deleted. Reload the list.")
    ensure_can_delete(_user, t, "hr", "masters", what="checklist template")  # no creator column: 'delete' decides
    db.query(HrChecklistItem).filter(HrChecklistItem.template_id == t.id).update({HrChecklistItem.template_id: None}, synchronize_session=False)
    db.delete(t)
    db.commit()
    return {"message": "Checklist template deleted"}
