"""Joiner / mover / leaver business logic for HR lifecycle events.

Closes security findings S-10 / C-10 / C-54 and workflow gaps P2-USR-14,
-16, -17 and -18 (docs/erp-review): an exit completed here reassigns every
piece of approval authority the leaver held, cancels their own pending
requests, deactivates the portal account and revokes every live session in
one transaction, so nothing is left waiting on someone who has gone.

Nothing in here commits — the route owns the transaction.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.sequential_id import next_sequential_id
from app.modules.hr.models.asset import HrAsset
from app.modules.hr.models.attendance import HrAttendanceRegularization
from app.modules.hr.models.employee_profile import HrEmployeeProfile, EMPLOYMENT_TYPES, WORKER_TYPES
from app.modules.hr.models.expense import HrExpenseClaim
from app.modules.hr.models.leave import HrLeaveRequest
from app.modules.hr.models.lifecycle import HrChecklistItem, HrChecklistTemplate, HrLifecycleEvent
from app.modules.hr.models.masters import HrDesignation, HrGrade
from app.modules.hr.models.travel import HrTravelRequest
from app.modules.hr.services import approvals as hr_approvals_svc
from app.modules.hr.services.employee_sync import apply_org_fields
from app.modules.hr.services.employees import _check_department_plant
from app.modules.hr.services.exit_guard import revoke_user_sessions
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.organization.services.department_heads import is_same_unit
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.buyer_responsibility import buyer_duties
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.rfq import RFQ
from app.utils.notifications import broadcast_notification, notify_user

MODULE_KEY = "hr"
ENTITY_TYPE = "hr_lifecycle_event"

EVENT_TYPE_LABELS = {
    "joining": "Joining", "confirmation": "Confirmation", "transfer": "Transfer",
    "promotion": "Promotion", "exit": "Exit",
}
HEAD_FLAGS = ("is_department_head", "is_project_head", "is_plant_head")
ROLE_FLAG_LABELS = {
    "is_department_head": "Department Head",
    "is_project_head": "Project Head",
    "is_plant_head": "Plant Head",
    "is_purchase_head": "Purchase Head",
    "is_director": "Senior manager",
    "is_partner": "Director",
    "is_finance_manager": "Finance Manager",
}
# PRs in these statuses are finished — the buyer no longer needs replacing.
P2P_CLOSED_STATUSES = ("closed", "rejected", "cancelled")
P2P_SLOTS = (
    # (id column, name column, approved_at column, label)
    ("approver_id", "approver_name", "department_head_approved_at", "Department Head"),
    ("project_head_id", "project_head_name", "project_head_approved_at", "Project Head"),
    ("plant_head_id", "plant_head_name", "plant_head_approved_at", "Plant Head"),
)
# Joining as one of these starts a probation (or training) period.
PROBATION_TYPES = ("trainee", "intern")



def _held_modules(user) -> list[str]:
    """Modules the person holds through roles / extra grants (plus any legacy
    pre-roles assigned_apps still on the row), in a stable order — not every
    module an admin can reach, which says nothing about what to strip."""
    derived = sorted({g.split(":", 1)[0] for g in user.effective_permissions if g.endswith(":view")})
    return list(dict.fromkeys(list(user.assigned_apps or []) + derived))


def _grant_count(user) -> int:
    """Roles + extra grants + legacy ERP ids an exit clears."""
    return len(user.roles or []) + len(user.granular_permissions or []) + len(user.erp_permissions or [])

def _now() -> datetime:
    return datetime.now(timezone.utc)


def user_label(u: User | None) -> str:
    if not u:
        return "—"
    return u.name or u.email


# ── Numbering, snapshot, checklist seeding ─────────────────────────────

def next_event_no(db: Session) -> str:
    return next_sequential_id(db, prefix=f"LC-{date.today().year}-", column=HrLifecycleEvent.event_no)


def get_profile(db: Session, user_id: int | None) -> HrEmployeeProfile | None:
    if not user_id:
        return None
    return db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user_id).first()


def event_profile(db: Session, event: HrLifecycleEvent) -> HrEmployeeProfile | None:
    """The HR employee record an event is about: its profile_id, else the
    account holder's profile (events raised before profile_id existed)."""
    if event.profile_id:
        p = db.get(HrEmployeeProfile, event.profile_id)
        if p is not None:
            return p
    return get_profile(db, event.user_id)


PROBATION_DUE_DAYS = 7  # "due soon" on the Confirmation card = probation ends within this many days


def probation_overview(db: Session, viewer: User) -> dict:
    """Who is on probation and waiting for confirmation (owner, 2026-12-10), inside the
    viewer's HR data access. The probation end date is the confirmation date: on that day HR
    is notified and the person is confirmed (app/tasks/hr_reminders.py)."""
    q = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.probation_status == "on_probation",
                                           HrEmployeeProfile.employment_status != "exited")
    scope = hr_approvals_svc.record_scope_filter(db, viewer)
    if scope is not None:
        q = q.filter(scope)
    rows = q.all()
    today = date.today()
    accounts = {u.id: u for u in db.query(User).filter(User.id.in_({p.user_id for p in rows if p.user_id} or {-1})).all()}
    people = []
    for p in rows:
        acc = accounts.get(p.user_id) if p.user_id else None
        end = p.probation_end_date
        people.append({
            "profile_id": p.id, "user_id": p.user_id, "has_login": p.user_id is not None,
            "name": (acc.name if acc is not None else None) or p.full_name or p.employee_code or f"Employee record #{p.id}",
            "employee_code": p.employee_code, "employment_type": p.employment_type,
            "date_of_joining": p.date_of_joining.isoformat() if p.date_of_joining else None,
            "probation_end_date": end.isoformat() if end else None,
            "days_left": (end - today).days if end else None,
        })
    people.sort(key=lambda x: (x["probation_end_date"] is None, x["probation_end_date"] or "", x["name"].lower()))
    due = sum(1 for x in people if x["days_left"] is not None and x["days_left"] <= PROBATION_DUE_DAYS)
    return {"on_probation": len(people), "due_soon": due, "people": people}


def _probation_choice(payload, employment_type: str) -> bool:
    """Probation on a joining: HR's explicit Yes / No (payload.probation) decides; a Yes needs
    the end date (= the confirmation date). Without the choice: the old rule (probation-type
    employment, or an end date given)."""
    choice = getattr(payload, "probation", None)
    if choice is None:
        return employment_type in PROBATION_TYPES or bool(payload.probation_end_date)
    if choice and not payload.probation_end_date:
        raise HTTPException(status_code=400, detail=(
            "Probation Status is On probation, so enter the Probation End Date — on that date HR is notified and the employee is "
            "confirmed. Or set Probation Status to Not applicable."))
    return bool(choice)


def _probation_text(profile: HrEmployeeProfile) -> str:
    end = profile.probation_end_date
    return f", on probation until {end.strftime('%d-%m-%Y')}" if end else ", on probation (no end date yet — set it on the record)"


def profile_label(db: Session, profile: HrEmployeeProfile | None) -> str:
    """Name of an HR record: the account holder's name, else the record's full name."""
    if profile is None:
        return "—"
    if profile.user_id:
        u = db.get(User, profile.user_id)
        if u:
            return user_label(u)
    if profile.full_name:
        return profile.full_name
    return f"Employee {profile.employee_code}" if profile.employee_code else f"Employee record #{profile.id}"


def validate_department_plant(db: Session, department_id: int | None, branch_id: int | None,
                              profile: HrEmployeeProfile | None, user: User | None) -> None:
    """A department tied to one plant can't be given to someone at another
    (same rule as HR › Employees). Checked only when the event changes the
    department or the plant; the unchanged one is taken from the person's
    record today."""
    if not department_id and not branch_id:
        return
    dept = department_id or (profile.department_id if profile else None) or (user.department_id if user else None)
    plant = branch_id or (profile.branch_id if profile else None) or (user.branch_id if user else None)
    _check_department_plant(db, dept, plant)


def match_department_id(db: Session, department_name: str | None) -> int | None:
    """Department whose name equals the free-text User.department
    (case-insensitive). None when there's no single obvious match."""
    if not department_name or not department_name.strip():
        return None
    rows = db.query(Department.id).filter(func.lower(Department.name) == department_name.strip().lower()).all()
    return rows[0][0] if len(rows) == 1 else None


def match_designation_id(db: Session, designation_name: str | None) -> int | None:
    if not designation_name or not designation_name.strip():
        return None
    row = db.query(HrDesignation.id).filter(func.lower(HrDesignation.name) == designation_name.strip().lower()).first()
    return row[0] if row else None


def snapshot_from_fields(db: Session, event: HrLifecycleEvent, user: User) -> None:
    """Capture where the employee is today into the from_* columns."""
    profile = get_profile(db, user.id)
    event.from_department_id = (profile.department_id if profile else None) or user.department_id or match_department_id(db, user.department)
    event.from_designation_id = (profile.designation_id if profile else None) or match_designation_id(db, user.designation)
    event.from_grade_id = profile.grade_id if profile else None
    event.from_branch_id = (profile.branch_id if profile else None) or user.branch_id
    event.from_manager_id = user.reporting_manager_id


def snapshot_from_profile(event: HrLifecycleEvent, profile: HrEmployeeProfile) -> None:
    """from_* columns for a person without a portal login (all on the HR record)."""
    event.from_department_id = profile.department_id
    event.from_designation_id = profile.designation_id
    event.from_grade_id = profile.grade_id
    event.from_branch_id = profile.branch_id
    event.from_manager_id = profile.reporting_manager_id


def seed_checklist(db: Session, event: HrLifecycleEvent) -> list[HrChecklistItem]:
    """Copy every active template for this event type onto the event. The checklist is HR's alone
    (owner, 2026-12-10): no line gets an owner, nobody outside HR is given a task."""
    templates = (
        db.query(HrChecklistTemplate)
        .filter(HrChecklistTemplate.event_type == event.event_type, HrChecklistTemplate.is_active == True)  # noqa: E712
        .order_by(HrChecklistTemplate.sort_order, HrChecklistTemplate.id)
        .all()
    )
    items = []
    for idx, t in enumerate(templates):
        item = HrChecklistItem(
            template_id=t.id, category=t.category, title=t.title, owner_user_id=None,
            status="pending", sort_order=t.sort_order if t.sort_order is not None else idx,
        )
        event.items.append(item)
        items.append(item)
    return items


def notify_item_owners(db: Session, event: HrLifecycleEvent, items: list[HrChecklistItem], actor_id: int | None) -> None:
    """Checklist lines carry no owner since 2026-12-10 (HR-only checklist), so nobody is told;
    lines made before that keep their old owner but are not notified again."""
    return

def subject_name(db: Session, event: HrLifecycleEvent) -> str:
    if event.user_id:
        u = db.get(User, event.user_id)
        if u:
            return user_label(u)
    if event.profile_id:
        p = db.get(HrEmployeeProfile, event.profile_id)
        if p is not None and (p.full_name or p.employee_code):
            return profile_label(db, p)
    return event.candidate_name or event.candidate_email or "candidate"


# ── Departments / approvals the person holds ───────────────────────────

def departments_headed(db: Session, user_id: int) -> list[tuple[Department, list[str]]]:
    out = []
    for d in db.query(Department).order_by(Department.name).all():
        slots = []
        if d.head_user_id == user_id:
            slots.append("head")
        if d.secondary_head_user_id == user_id:
            slots.append("secondary")
        if user_id in (d.additional_head_user_ids or []):
            slots.append("additional")
        if slots:
            out.append((d, slots))
    return out


def replace_department_head(dept: Department, old_id: int, new_id: int | None) -> None:
    """Swap `old_id` out of every head slot of `dept` for `new_id` (or
    remove it when new_id is None) without creating duplicates."""
    heads = [dept.head_user_id, dept.secondary_head_user_id] + list(dept.additional_head_user_ids or [])
    replaced: list[int] = []
    for h in heads:
        if h is None:
            continue
        v = new_id if h == old_id else h
        if v is not None and v not in replaced:
            replaced.append(v)
    dept.head_user_id = replaced[0] if replaced else None
    dept.secondary_head_user_id = replaced[1] if len(replaced) > 1 else None
    dept.additional_head_user_ids = replaced[2:]


def pending_p2p_approvals(db: Session, user_id: int) -> list[tuple[P2PRequest, list[tuple[str, str, str, str]]]]:
    """PRs still waiting on `user_id` in a Department/Project/Plant Head slot.
    Only 'submitted' PRs are awaiting head approval (see
    P2PRequest.pending_approval_roles and _check_approve_access)."""
    rows = (
        db.query(P2PRequest)
        .filter(P2PRequest.status == "submitted")
        .filter(or_(P2PRequest.approver_id == user_id, P2PRequest.project_head_id == user_id, P2PRequest.plant_head_id == user_id))
        .order_by(P2PRequest.id)
        .all()
    )
    out = []
    for pr in rows:
        slots = [s for s in P2P_SLOTS if getattr(pr, s[0]) == user_id and getattr(pr, s[2]) is None]
        if slots:
            out.append((pr, slots))
    return out


_KIND_ENTITY = {
    "leave": hr_approvals_svc.LEAVE_ENTITY, "regularization": hr_approvals_svc.REGULARIZATION_ENTITY,
    "travel": hr_approvals_svc.TRAVEL_ENTITY, "claim": hr_approvals_svc.EXPENSE_ENTITY,
}


def _of_person(model, profile: HrEmployeeProfile | None, user_id: int | None):
    """Filter for the rows of one person in a time table: by HR record when there is one, else by the account."""
    if profile is not None:
        return model.profile_id == profile.id
    return model.user_id == user_id


def _pending_hr_approval_queries(db: Session, user_id: int):
    return [
        ("leave", "Leave request", db.query(HrLeaveRequest).filter(HrLeaveRequest.approver_id == user_id, HrLeaveRequest.status == "pending")),
        ("regularization", "Attendance regularization", db.query(HrAttendanceRegularization).filter(HrAttendanceRegularization.approver_id == user_id, HrAttendanceRegularization.status == "pending")),
        ("travel", "Travel request", db.query(HrTravelRequest).filter(HrTravelRequest.approver_id == user_id, HrTravelRequest.status == "pending")),
        ("claim", "Expense claim", db.query(HrExpenseClaim).filter(HrExpenseClaim.approver_id == user_id, HrExpenseClaim.status == "submitted")),
    ]


def reroute_pending_requests(db: Session, requester_id: int, old_mgr_id: int | None, new_mgr_id: int | None, actor: User | None) -> list[str]:
    """Move `requester_id`'s pending leave / regularization / travel requests
    and submitted claims from the old reporting manager to the new one, when
    the manager changes (transfer/promotion, HR profile edit). The approver is
    captured at submission, so without this they'd stay with the old manager.
    A new manager of None (or the requester themself) sends them to the HR
    queue. The new manager gets one approval notification. Does not commit;
    returns the moved refs."""
    if not old_mgr_id or old_mgr_id == new_mgr_id:
        return []
    target = new_mgr_id if new_mgr_id and new_mgr_id != requester_id else None
    moved: list[str] = []
    for _kind, label, q in _pending_hr_approval_queries(db, old_mgr_id):
        for row in q.filter_by(user_id=requester_id).all():
            row.approver_id = target  # display column (and routing for pre-engine requests)
            moved.append(f"{label} {_ref(row)}")
    # Engine-routed requests: move the old manager's open approval steps too.
    engine_moved = hr_approvals_svc.reroute_requester_steps(db, requester_id, old_mgr_id, target, actor)
    moved += [m for m in engine_moved if not any(m in x for x in moved)]
    if not moved:
        return []
    requester = db.get(User, requester_id)
    record_audit(
        db, entity_type="user", entity_id=requester_id, action="update", module_key=MODULE_KEY,
        summary=(
            f"{len(moved)} pending request(s) of {user_label(requester)} moved from {_name_of(db, User, old_mgr_id) or 'the old manager'} "
            f"to {_name_of(db, User, target) or 'the HR queue'} after a reporting-manager change: {', '.join(moved)}"
        ),
        old_value={"approver_id": old_mgr_id}, new_value={"approver_id": target, "requests": moved},
        user_id=actor.id if actor else None,
    )
    if target:
        notify_user(
            db, target, title=f"{len(moved)} request(s) from {user_label(requester)} need your approval",
            message=(
                f"{user_label(requester)} now reports to you, so their pending request(s) moved to you: "
                f"{', '.join(moved)}. Review them in HR > Approvals."
            ),
            notification_type="hr_approval_rerouted", entity_type="user", entity_id=requester_id, teams=True,
        )
    return moved


def _ref(row) -> str:
    return getattr(row, "request_no", None) or getattr(row, "claim_no", None) or f"#{row.id}"


def _names(db: Session, ids: set[int]) -> dict[int, str]:
    ids = {i for i in ids if i}
    if not ids:
        return {}
    return {u.id: user_label(u) for u in db.query(User).filter(User.id.in_(ids)).all()}


# ── Impact preview ──────────────────────────────────────────────────────

def compute_impact(db: Session, event: HrLifecycleEvent) -> dict[str, Any]:
    """Everything the person holds that a leaver (or mover) completion
    would have to deal with. Read-only."""
    if not event.user_id:
        return {
            "user": None, "event_type": event.event_type, "needs_handover": False,
            "pending_checklist_items": [
                {"id": i.id, "title": i.title, "category": i.category, "owner_user_id": i.owner_user_id}
                for i in event.items if i.status == "pending"
            ],
            "unreturned_assets": [], "direct_reportees": [], "departments_headed": [], "role_flags": [],
            "pending_hr_approvals": [], "pending_workflow_approvals": [], "pending_p2p_approvals": [], "p2p_buyer_requests": [],
            "checklist_items_owned": [], "templates_owned": [], "own_open_requests": [],
            "own_open_p2p_requests": [], "auto_buyer_categories": [], "warnings": [],
            "apps": [], "permission_grants_count": 0, "is_admin": False,
            "blockers": {"pending_checklist_items": 0, "unreturned_assets": 0},
        }
    uid = event.user_id
    user = db.get(User, uid)
    warnings: list[str] = []

    pending_items = [i for i in event.items if i.status == "pending"]
    owner_names = _names(db, {i.owner_user_id for i in pending_items if i.owner_user_id})

    assets = (
        db.query(HrAsset)
        .filter(HrAsset.current_holder_id == uid, HrAsset.is_deleted == False)  # noqa: E712
        .order_by(HrAsset.asset_code).all()
    )
    reportees = (
        db.query(User).filter(User.reporting_manager_id == uid, User.is_active == True, User.id != uid)  # noqa: E712
        .order_by(User.name).all()
    )
    depts = departments_headed(db, uid)
    flags = [f for f in ROLE_FLAG_LABELS if getattr(user, f, False)] if user else []

    hr_approvals = []
    for kind, label, q in _pending_hr_approval_queries(db, uid):
        for row in q.all():
            hr_approvals.append({"kind": kind, "label": label, "id": row.id, "ref": _ref(row), "requester_id": row.user_id})
    req_names = _names(db, {a["requester_id"] for a in hr_approvals})
    for a in hr_approvals:
        a["requester_name"] = req_names.get(a["requester_id"])
    # Open approval-engine steps addressed to the person, in every module
    # (HR requests already listed above are left out).
    listed = {(_KIND_ENTITY[a["kind"]], a["id"]) for a in hr_approvals}
    workflow_approvals = [s for s in hr_approvals_svc.pending_steps_of(db, uid) if (s["entity_type"], s["entity_id"]) not in listed]

    p2p = pending_p2p_approvals(db, uid)
    p2p_req_names = _names(db, {pr.requested_by_id for pr, _ in p2p if pr.requested_by_id})
    buyer_rows = (
        db.query(P2PRequest)
        .filter(P2PRequest.status.notin_(P2P_CLOSED_STATUSES),
                (P2PRequest.assigned_buyer_id == uid)  # or the buyer of one of its lines (2026-10-27)
                | P2PRequest.id.in_(db.query(P2PRequestItem.p2p_request_id).filter(P2PRequestItem.buyer_id == uid)))
        .order_by(P2PRequest.id).all()
    )

    other_items = (
        db.query(HrChecklistItem, HrLifecycleEvent)
        .join(HrLifecycleEvent, HrLifecycleEvent.id == HrChecklistItem.event_id)
        .filter(
            HrChecklistItem.owner_user_id == uid, HrChecklistItem.status == "pending",
            HrLifecycleEvent.id != event.id, HrLifecycleEvent.status.in_(("draft", "in_progress")),
        ).all()
    )
    templates = db.query(HrChecklistTemplate).filter(HrChecklistTemplate.default_owner_user_id == uid).all()

    own = []
    # Leave and corrections belong to the person's HR record (owner, 2026-12-08); the account is only the fallback
    # for an old row that has no record.
    leaver = get_profile(db, uid)
    for row in db.query(HrLeaveRequest).filter(_of_person(HrLeaveRequest, leaver, uid), HrLeaveRequest.status == "pending").all():
        own.append({"kind": "leave", "label": "Leave request", "id": row.id, "ref": row.request_no, "status": row.status, "action": "cancel"})
    for row in db.query(HrAttendanceRegularization).filter(_of_person(HrAttendanceRegularization, leaver, uid), HrAttendanceRegularization.status == "pending").all():
        own.append({"kind": "regularization", "label": "Attendance regularization", "id": row.id, "ref": row.request_no, "status": row.status, "action": "cancel"})
    for row in db.query(HrTravelRequest).filter(HrTravelRequest.user_id == uid, HrTravelRequest.status.in_(("pending", "approved"))).all():
        own.append({
            "kind": "travel", "label": "Travel request", "id": row.id, "ref": row.request_no, "status": row.status,
            "action": "cancel" if row.status == "pending" else "keep",
        })
    for row in db.query(HrExpenseClaim).filter(HrExpenseClaim.user_id == uid, HrExpenseClaim.status.in_(("draft", "submitted", "approved"))).all():
        own.append({
            "kind": "claim", "label": "Expense claim", "id": row.id, "ref": row.claim_no, "status": row.status,
            "action": "cancel" if row.status == "draft" else "keep",
            "amount": float(row.total_amount or 0),
        })
    kept_claims = [o for o in own if o["kind"] == "claim" and o["action"] == "keep"]
    if kept_claims:
        warnings.append(
            f"{len(kept_claims)} expense claim(s) are submitted or approved but not paid — settle them in the full & final "
            "settlement in ADP; they are not cancelled."
        )

    own_p2p = (
        db.query(P2PRequest)
        .filter(P2PRequest.requested_by_id == uid, P2PRequest.status.notin_(P2P_CLOSED_STATUSES))
        .order_by(P2PRequest.id).all()
    )
    if own_p2p:
        warnings.append(
            f"{len(own_p2p)} purchase requisition(s) raised by this person are still open. They are not cancelled — "
            "the purchaser and approvers carry on; ask the department to take them over."
        )

    duties = buyer_duties(db, uid) if user else {"categories": []}
    owns = [f"the {c} category" for c in duties["categories"]]
    if owns:
        warnings.append(
            f"{user.name or user.email} is the purchaser of {', '.join(owns)} — pick another purchaser for these categories in "
            "Procurement › Settings › Purchaser responsibility before they leave. "
            "Until then new requisition lines for these categories get no purchaser and Purchase must assign them by hand."
        )

    needs_handover = bool(reportees or depts or hr_approvals or workflow_approvals or p2p or buyer_rows or other_items or templates)
    # Module access an exit strips (complete_exit step 9); shown so HR knows what goes.
    apps = _held_modules(user) if user else []
    permission_grants_count = _grant_count(user) if user else 0
    if event.event_type in ("transfer", "promotion"):
        needs_handover = False  # optional for movers; asked for explicitly on completion

    return {
        "user": {"id": user.id, "name": user.name, "email": user.email, "is_active": user.is_active} if user else None,
        "event_type": event.event_type,
        "pending_checklist_items": [
            {"id": i.id, "title": i.title, "category": i.category, "owner_user_id": i.owner_user_id,
             "owner_name": owner_names.get(i.owner_user_id)}
            for i in pending_items
        ],
        "unreturned_assets": [
            {"id": a.id, "asset_code": a.asset_code, "name": a.name, "category": a.category,
             "serial_number": a.serial_number, "status": a.status}
            for a in assets
        ],
        "direct_reportees": [
            {"id": r.id, "name": r.name, "email": r.email, "designation": r.designation, "department": r.department}
            for r in reportees
        ],
        "departments_headed": [{"id": d.id, "name": d.name, "code": d.code, "slots": slots} for d, slots in depts],
        "role_flags": [{"flag": f, "label": ROLE_FLAG_LABELS[f]} for f in flags],
        "pending_hr_approvals": hr_approvals,
        "pending_workflow_approvals": workflow_approvals,
        "pending_p2p_approvals": [
            {"id": pr.id, "p2p_number": pr.p2p_number, "roles": [s[3] for s in slots],
             "requested_by_id": pr.requested_by_id, "requested_by_name": p2p_req_names.get(pr.requested_by_id),
             "department": pr.department}
            for pr, slots in p2p
        ],
        "p2p_buyer_requests": [{"id": pr.id, "p2p_number": pr.p2p_number, "status": pr.status} for pr in buyer_rows],
        "checklist_items_owned": [
            {"id": it.id, "title": it.title, "event_id": ev.id, "event_no": ev.event_no} for it, ev in other_items
        ],
        "templates_owned": [{"id": t.id, "title": t.title, "event_type": t.event_type} for t in templates],
        "own_open_requests": own,
        "own_open_p2p_requests": [{"id": pr.id, "p2p_number": pr.p2p_number, "status": pr.status} for pr in own_p2p],
        "auto_buyer_categories": duties["categories"],  # name kept for the frontend type; now the Item Master categories this person buys
        "apps": apps,
        "permission_grants_count": permission_grants_count,
        "is_admin": bool(user and user.role == "admin"),
        "needs_handover": needs_handover,
        "blockers": {"pending_checklist_items": len(pending_items), "unreturned_assets": len(assets)},
        "warnings": warnings,
    }


# ── Validation helpers ──────────────────────────────────────────────────

def load_active_user(db: Session, user_id: int, role: str) -> User:
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=400, detail=f"The {role} (user #{user_id}) doesn't exist. Pick someone from the list again.")
    if not u.is_active:
        raise HTTPException(
            status_code=400,
            detail=f"{user_label(u)} is deactivated, so they can't be the {role}. Pick an active employee.",
        )
    return u


def ensure_not_self_manager(db: Session, actor: User | None, manager_id: int | None, employee: User | int | None) -> None:
    """A non-admin may not make themself someone's reporting manager: that person's leave / expense / document approvals
    would come to the actor (same rule and wording as the Department route; security review 2026-11-25, M-2)."""
    from app.core.permission_registry import is_admin_user

    if not manager_id or actor is None or manager_id != actor.id or is_admin_user(actor):
        return
    emp = employee if isinstance(employee, User) else (db.get(User, employee) if employee else None)
    if emp is not None and emp.reporting_manager_id == manager_id:
        return  # already their manager: saving the form again is not a change
    name = (emp.name or emp.email) if emp else "this employee"
    raise HTTPException(
        status_code=403,
        detail=f"You cannot make yourself {name}'s reporting manager - their approvals would come to you. "
               "Ask an admin or another user with HR > Employees 'Edit' to do it.",
    )


def ensure_not_self_handover(actor: User | None, handover_id: int | None) -> None:
    """A non-admin may not name themself the handover person on an exit or move: the leaver's reportees,
    department head slots and pending approvals would all move to the person doing the paperwork
    (security review 2026-11-26, AZA-8)."""
    from app.core.permission_registry import is_admin_user

    if not handover_id or actor is None or handover_id != actor.id or is_admin_user(actor):
        return
    raise HTTPException(
        status_code=403,
        detail="You cannot name yourself the handover person - the reportees, head slots and pending approvals would all come to you. "
               "Pick the successor or the employee's manager, or ask an admin to take the handover.",
    )


def validate_refs(db: Session, *, department_id=None, branch_id=None, designation_id=None, grade_id=None, manager_id=None, subject_user_id=None,
                  actor: User | None = None) -> None:
    if department_id and not db.get(Department, department_id):
        raise HTTPException(status_code=400, detail=f"Department #{department_id} doesn't exist. Pick one from the list, or add it in Organization > Departments.")
    if branch_id and not db.get(Branch, branch_id):
        raise HTTPException(status_code=400, detail=f"Plant #{branch_id} doesn't exist. Pick one from the list, or add it in Organization > Plants.")
    if designation_id:
        d = db.get(HrDesignation, designation_id)
        if not d:
            raise HTTPException(status_code=400, detail=f"Designation #{designation_id} doesn't exist. Pick one from the list, or add it in HR > Masters > Designations.")
        if not d.is_active:
            raise HTTPException(status_code=400, detail=f"Designation '{d.name}' is inactive. Re-activate it in HR > Masters or pick another.")
    if grade_id:
        g = db.get(HrGrade, grade_id)
        if not g:
            raise HTTPException(status_code=400, detail=f"Grade #{grade_id} doesn't exist. Pick one from the list, or add it in HR > Masters > Grades.")
        if not g.is_active:
            raise HTTPException(status_code=400, detail=f"Grade '{g.code}' is inactive. Re-activate it in HR > Masters or pick another.")
    if manager_id:
        if subject_user_id and manager_id == subject_user_id:
            raise HTTPException(status_code=400, detail="An employee can't be their own reporting manager. Pick a different manager.")
        ensure_not_self_manager(db, actor, manager_id, subject_user_id)
        load_active_user(db, manager_id, "reporting manager")


# ── Completion ─────────────────────────────────────────────────────────

def _audit_user(db: Session, target: User, summary: str, old: dict, new: dict, actor: User) -> None:
    record_audit(
        db, entity_type="user", entity_id=target.id, action="update", module_key=MODULE_KEY,
        summary=summary, old_value=old, new_value=new, user_id=actor.id,
    )


def _ensure_profile(db: Session, user: User, actor: User) -> tuple[HrEmployeeProfile, bool]:
    profile = get_profile(db, user.id)
    if profile:
        return profile, False
    profile = HrEmployeeProfile(
        user_id=user.id,
        department_id=user.department_id or match_department_id(db, user.department),
        designation_id=match_designation_id(db, user.designation),
        branch_id=user.branch_id,
        employment_status="active",
        created_by_id=actor.id, updated_by_id=actor.id,
    )
    db.add(profile)
    db.flush()
    return profile, True


def _name_of(db: Session, model, obj_id: int | None, attr: str = "name") -> str | None:
    if not obj_id:
        return None
    obj = db.get(model, obj_id)
    return getattr(obj, attr, None) if obj else None


def ensure_joining_can_activate(user: User, profile: HrEmployeeProfile | None) -> None:
    """A joining may re-activate an account only for an exited rehire.
    Any other deactivated account was switched off by an admin (security
    incident, removed from Azure, ...), and re-activating it is admin-only
    (Users & Roles > Activate)."""
    if user.is_active or (profile is not None and profile.employment_status == "exited"):
        return
    raise HTTPException(
        status_code=409,
        detail=(
            f"{user_label(user)}'s portal account was deactivated by an admin, and they aren't an exited employee being "
            "rehired, so a joining can't switch it back on. Ask an admin to re-activate the account in Users & Roles "
            "first, then complete this joining."
        ),
    )


def _check_code_free(db: Session, code: str | None, own_profile_id: int | None) -> None:
    if not code or not code.strip():
        return
    q = db.query(HrEmployeeProfile).filter(func.lower(HrEmployeeProfile.employee_code) == code.strip().lower())
    if own_profile_id:
        q = q.filter(HrEmployeeProfile.id != own_profile_id)
    clash = q.first()
    if clash:
        raise HTTPException(status_code=409, detail=f"Work ID '{code.strip()}' is already used by {profile_label(db, clash)}. Enter a different Work ID.")


def _joining_employment_type(payload, profile: HrEmployeeProfile | None) -> str:
    # Not bound by the Employees > Employment Type visibility rule (owner decision pending).
    employment_type = payload.employment_type or (profile.employment_type if profile else None) or "permanent"
    if employment_type not in EMPLOYMENT_TYPES:
        raise HTTPException(status_code=400, detail=f"Employment type '{employment_type}' isn't valid. Use one of: {', '.join(EMPLOYMENT_TYPES)}.")
    return employment_type


def complete_worker_joining(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """Joining (rehire) of an HR record without a portal login: everything
    lives on the HR record, including manager and date of joining."""
    profile = _require_event_profile(db, event)
    name = profile_label(db, profile)
    if profile.employment_status not in ("onboarding", "exited"):
        raise HTTPException(
            status_code=409,
            detail=(f"{name} is already an employee with status '{profile.employment_status}'. A joining is only for new hires or "
                    "rehires — use a transfer or promotion event to change their department, plant or manager."),
        )
    employment_type = _joining_employment_type(payload, profile)
    _check_code_free(db, payload.employee_code, profile.id)
    validate_refs(db, department_id=event.to_department_id, branch_id=event.to_branch_id, designation_id=event.to_designation_id,
                  grade_id=event.to_grade_id, manager_id=event.to_manager_id, actor=actor)
    validate_department_plant(db, event.to_department_id, event.to_branch_id, profile, None)
    rehire = profile.employment_status == "exited"
    on_probation = _probation_choice(payload, employment_type)
    doj = event.effective_date or date.today()
    profile.employment_type = employment_type
    profile.employment_status = "active"
    profile.probation_status = "on_probation" if on_probation else "not_applicable"
    if payload.employee_code:
        profile.employee_code = payload.employee_code.strip()
    if on_probation and payload.probation_end_date:
        profile.probation_end_date = payload.probation_end_date
    elif not on_probation:
        profile.probation_end_date = None
    changes = [f"Employee record updated — status active, employment type {employment_type}{_probation_text(profile) if on_probation else ', no probation'}",
               f"Date of joining set to {doj.strftime('%d-%m-%Y')}"]
    changes += _apply_worker_org(db, event, profile)
    profile.date_of_joining = doj
    if rehire:
        profile.date_of_exit = None
        profile.exit_reason = None
        changes.append("Rehire: previous exit cleared")
    profile.updated_by_id = actor.id
    return {"changes": changes, "profile_id": profile.id, "employment_status": profile.employment_status,
            "probation_status": profile.probation_status}


def complete_joining(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    if not event.user_id and not event.profile_id:
        # Raised for a name: completing it creates the HR employee record (no portal account, owner 2026-12-04).
        name = (event.candidate_name or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail=f"{event.event_no} has no joiner name. Edit the event, enter the name, then complete it.")
        wt = event.worker_type or "office"
        missing = [label for label, ok in (
            ("Plant", event.to_branch_id or wt == "office"),
            ("Department", event.to_department_id or wt not in ("office", "factory")),
        ) if not ok]
        if missing:
            raise HTTPException(status_code=400, detail=(
                f"{event.event_no}: a {WORKER_TYPES.get(wt, wt).lower()} joiner needs {' and '.join(missing)}. "
                "Edit the event, pick it, then complete the joining."))
        profile = HrEmployeeProfile(user_id=None, full_name=name, employment_status="onboarding", org_fields_locked=True,
                                    worker_type=event.worker_type or "office", created_by_id=actor.id, updated_by_id=actor.id)
        db.add(profile)
        db.flush()
        event.profile_id = profile.id
    if not event.user_id and event.profile_id:
        return complete_worker_joining(db, event, payload, actor)
    if not event.user_id:
        raise HTTPException(
            status_code=400,
            detail=(
                "This joining isn't linked to a portal user yet. Once the new joiner's Microsoft account exists and they "
                "(or an admin sync) have created their portal user, use 'Link user' on this event, then complete it."
            ),
        )
    user = db.get(User, event.user_id)
    profile = get_profile(db, user.id)
    ensure_joining_can_activate(user, profile)
    if profile and profile.employment_status not in ("onboarding", "exited"):
        raise HTTPException(
            status_code=409,
            detail=(
                f"{user_label(user)} is already an employee with status '{profile.employment_status}'. A joining is only for new "
                "hires or rehires — use a transfer or promotion event to change their department, designation or manager."
            ),
        )
    employment_type = _joining_employment_type(payload, profile)
    _check_code_free(db, payload.employee_code, profile.id if profile else None)
    validate_refs(db, department_id=event.to_department_id, branch_id=event.to_branch_id, designation_id=event.to_designation_id,
                  grade_id=event.to_grade_id, manager_id=event.to_manager_id, subject_user_id=user.id, actor=actor)
    validate_department_plant(db, event.to_department_id, event.to_branch_id, profile, user)

    created = False
    if not profile:
        profile, created = _ensure_profile(db, user, actor)
    rehire = profile.employment_status == "exited"
    if profile.employment_status == "onboarding":
        # Raised/linked joinings leave Azure in charge of org fields until now.
        profile.org_fields_locked = True
    on_probation = _probation_choice(payload, employment_type)
    profile.employment_type = employment_type
    profile.employment_status = "active"
    profile.probation_status = "on_probation" if on_probation else "not_applicable"
    if payload.employee_code:
        profile.employee_code = payload.employee_code.strip()
    if on_probation and payload.probation_end_date:
        profile.probation_end_date = payload.probation_end_date
    elif not on_probation:
        profile.probation_end_date = None
    if event.to_department_id:
        profile.department_id = event.to_department_id
    if event.to_designation_id:
        profile.designation_id = event.to_designation_id
    if event.to_grade_id:
        profile.grade_id = event.to_grade_id
    if event.to_branch_id:
        profile.branch_id = event.to_branch_id
    if rehire:
        profile.date_of_exit = None
        profile.exit_reason = None
    profile.updated_by_id = actor.id

    old_user = {"department": user.department, "designation": user.designation, "branch_id": user.branch_id,
                "reporting_manager_id": user.reporting_manager_id, "date_of_joining": user.date_of_joining, "is_active": user.is_active}
    doj = event.effective_date or date.today()
    user.date_of_joining = doj
    if event.to_manager_id:
        user.reporting_manager_id = event.to_manager_id
    apply_org_fields(db, user, profile)
    if rehire:
        user.is_active = True  # only an exited rehire is re-activated (see ensure_joining_can_activate)
    new_user = {"department": user.department, "designation": user.designation, "branch_id": user.branch_id,
                "reporting_manager_id": user.reporting_manager_id, "date_of_joining": user.date_of_joining, "is_active": user.is_active}
    _audit_user(db, user, f"Joining {event.event_no} completed for {user_label(user)}", old_user, new_user, actor)

    changes = [
        f"Employee profile {'created' if created else 'updated'} — status active, employment type {employment_type}{_probation_text(profile) if on_probation else ', no probation'}",
        f"Date of joining set to {doj.strftime('%d-%m-%Y')}",
    ]
    if rehire:
        changes.append("Rehire: previous exit cleared and the portal account re-activated")
        kept_apps = _held_modules(user)
        kept_grants = _grant_count(user)
        if kept_apps or kept_grants or user.role == "admin":
            # Exited before exits started removing module access: say exactly
            # what came back so an admin can review it instead of it returning silently.
            line = (
                f"Portal account re-activated WITH its access from before the exit: apps {', '.join(kept_apps) or 'none'}; "
                f"{kept_grants} permission grant(s)"
            )
            if user.role == "admin":
                line += "; admin role"
            changes.append(line + ". Review it in Users & Roles and remove anything this rehire no longer needs")
        else:
            changes.append("Portal account re-activated with no modules: ask an admin to grant apps in Users & Roles")
    for label, before, after in (
        ("Department", old_user["department"], user.department),
        ("Designation", old_user["designation"], user.designation),
        ("Reporting manager", _name_of(db, User, old_user["reporting_manager_id"]), _name_of(db, User, user.reporting_manager_id)),
        ("Plant", _name_of(db, Branch, old_user["branch_id"]), _name_of(db, Branch, user.branch_id)),
    ):
        if before != after:
            changes.append(f"{label}: {before or '—'} → {after or '—'}")
    return {"changes": changes, "profile_id": profile.id, "employment_status": profile.employment_status,
            "probation_status": profile.probation_status}


def complete_confirmation(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    profile = event_profile(db, event)
    name = subject_name(db, event)
    if not profile:
        raise HTTPException(
            status_code=409,
            detail=f"{name} has no employee profile yet, so there is no probation to confirm. Create their profile in HR > Employees first.",
        )
    if profile.probation_status != "on_probation" and profile.employment_status != "onboarding":
        raise HTTPException(
            status_code=409,
            detail=f"{name}'s probation status is '{profile.probation_status.replace('_', ' ')}', not on probation, so there is nothing to confirm. Cancel this event if it was raised by mistake.",
        )
    confirm_date = event.effective_date or date.today()
    changes = [f"Probation: {profile.probation_status.replace('_', ' ')} → confirmed", f"Confirmation date set to {confirm_date.strftime('%d-%m-%Y')}"]
    if profile.employment_status == "onboarding":
        changes.append("Status: onboarding → active")
    profile.employment_status = "active"
    profile.probation_status = "confirmed"
    profile.confirmation_date = confirm_date
    profile.probation_end_date = confirm_date  # one date: probation ends on the confirmation date
    profile.updated_by_id = actor.id
    return {"changes": changes}


def _reassign_p2p(db: Session, user_id: int, new_user: User, actor: User, event: HrLifecycleEvent) -> tuple[list[str], list[str]]:
    """Move every pending P2P head-approval slot from user_id to new_user.
    A slot is left alone (and reported) when new_user raised that PR —
    they can't approve their own requisition."""
    changes, conflicts = [], []
    for pr, slots in pending_p2p_approvals(db, user_id):
        if pr.requested_by_id == new_user.id:
            conflicts.append(
                f"{pr.p2p_number}: {user_label(new_user)} raised this PR, so it can't be handed to them — reassign its "
                f"{', '.join(s[3] for s in slots)} approval manually in P2P."
            )
            continue
        old = {s[0]: getattr(pr, s[0]) for s in slots}
        for id_col, name_col, _at, _label in slots:
            setattr(pr, id_col, new_user.id)
            setattr(pr, name_col, new_user.name)
        record_audit(
            db, entity_type="p2p_request", entity_id=pr.id, action="update", module_key=MODULE_KEY,
            summary=f"{', '.join(s[3] for s in slots)} approval on {pr.p2p_number} reassigned to {user_label(new_user)} ({event.event_no})",
            old_value=old, new_value={s[0]: new_user.id for s in slots}, user_id=actor.id,
        )
        changes.append(f"{pr.p2p_number}: {', '.join(s[3] for s in slots)} approval → {user_label(new_user)}")
    return changes, conflicts


def _clear_flags(db: Session, user: User, flags, actor: User, event: HrLifecycleEvent) -> list[str]:
    cleared = [f for f in flags if getattr(user, f, False)]
    if not cleared:
        return []
    for f in cleared:
        setattr(user, f, False)
    _audit_user(db, user, f"Approval roles removed from {user_label(user)} ({event.event_no}): {', '.join(ROLE_FLAG_LABELS[f] for f in cleared)}",
                {f: True for f in cleared}, {f: False for f in cleared}, actor)
    return [ROLE_FLAG_LABELS[f] for f in cleared]


def _require_event_profile(db: Session, event: HrLifecycleEvent) -> HrEmployeeProfile:
    profile = event_profile(db, event)
    if profile is None:
        raise HTTPException(
            status_code=409,
            detail=(f"The HR employee record of {event.event_no} no longer exists — it may have been deleted in HR > Employees. "
                    "Cancel this event and raise a new one for the right employee."),
        )
    return profile


def _apply_worker_org(db: Session, event: HrLifecycleEvent, profile: HrEmployeeProfile) -> list[str]:
    """Write the event's to_* fields onto an HR record without a login; returns the change lines."""
    changes: list[str] = []
    for label, attr, new_id, model in (
        ("Department", "department_id", event.to_department_id, Department),
        ("Plant", "branch_id", event.to_branch_id, Branch),
        ("Designation", "designation_id", event.to_designation_id, HrDesignation),
    ):
        if new_id and getattr(profile, attr) != new_id:
            changes.append(f"{label}: {_name_of(db, model, getattr(profile, attr)) or '—'} → {_name_of(db, model, new_id)}")
            setattr(profile, attr, new_id)
    if event.to_grade_id and profile.grade_id != event.to_grade_id:
        changes.append(f"Grade: {_name_of(db, HrGrade, profile.grade_id, 'code') or '—'} → {_name_of(db, HrGrade, event.to_grade_id, 'code')}")
        profile.grade_id = event.to_grade_id
    if event.to_manager_id and profile.reporting_manager_id != event.to_manager_id:
        changes.append(f"Reporting manager: {_name_of(db, User, profile.reporting_manager_id) or '—'} → {_name_of(db, User, event.to_manager_id)}")
        profile.reporting_manager_id = event.to_manager_id
    return changes


def complete_worker_move(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """Transfer or promotion of an HR record without a portal login. Such a
    person holds no approvals or head slots, so there is nothing to hand over."""
    profile = _require_event_profile(db, event)
    if not any((event.to_department_id, event.to_branch_id, event.to_designation_id, event.to_grade_id, event.to_manager_id)):
        raise HTTPException(
            status_code=400,
            detail="Nothing to apply — set at least one of the new department, plant, grade or reporting manager on this event, then complete it.",
        )
    validate_refs(db, department_id=event.to_department_id, branch_id=event.to_branch_id, designation_id=event.to_designation_id,
                  grade_id=event.to_grade_id, manager_id=event.to_manager_id, actor=actor)
    validate_department_plant(db, event.to_department_id, event.to_branch_id, profile, None)
    changes = _apply_worker_org(db, event, profile)
    profile.updated_by_id = actor.id
    return {"changes": changes, "conflicts": [], "profile_id": profile.id}


def complete_move(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """Transfer or promotion: apply the to_* fields to profile + user."""
    if not event.user_id:
        return complete_worker_move(db, event, payload, actor)
    user = db.get(User, event.user_id)
    to_fields = (event.to_department_id, event.to_branch_id, event.to_designation_id, event.to_grade_id, event.to_manager_id)
    if not any(to_fields):
        raise HTTPException(
            status_code=400,
            detail="Nothing to apply — set at least one of the new department, plant, designation, grade or reporting manager on this event, then complete it.",
        )
    validate_refs(db, department_id=event.to_department_id, branch_id=event.to_branch_id, designation_id=event.to_designation_id,
                  grade_id=event.to_grade_id, manager_id=event.to_manager_id, subject_user_id=user.id, actor=actor)
    validate_department_plant(db, event.to_department_id, event.to_branch_id, event_profile(db, event), user)
    bad_flags = [f for f in payload.clear_head_flags if f not in HEAD_FLAGS]
    if bad_flags:
        raise HTTPException(status_code=400, detail=f"Unknown head flag(s) {', '.join(bad_flags)}. Use any of: {', '.join(HEAD_FLAGS)}.")
    if payload.department_head_slots not in ("keep", "remove", "reassign"):
        raise HTTPException(status_code=400, detail="department_head_slots must be 'keep', 'remove' or 'reassign'.")
    handover = None
    if payload.department_head_slots == "reassign" or payload.reassign_pending_approvals:
        handover_id = payload.handover_to_id or event.handover_to_id
        if not handover_id:
            raise HTTPException(
                status_code=400,
                detail="Pick who takes over (the successor) — it's needed to reassign the old department head slot or the pending P2P approvals.",
            )
        if handover_id == user.id:
            raise HTTPException(status_code=400, detail="The successor can't be the same person who is moving. Pick someone else.")
        ensure_not_self_handover(actor, handover_id)
        handover = load_active_user(db, handover_id, "successor")
        event.handover_to_id = handover.id

    profile, created = _ensure_profile(db, user, actor)
    changes: list[str] = []
    if created:
        changes.append("Employee profile created (there was none)")
    for label, attr, new_id, model in (
        ("Department", "department_id", event.to_department_id, Department),
        ("Plant", "branch_id", event.to_branch_id, Branch),
        ("Designation", "designation_id", event.to_designation_id, HrDesignation),
    ):
        if new_id and getattr(profile, attr) != new_id:
            changes.append(f"{label}: {_name_of(db, model, getattr(profile, attr)) or '—'} → {_name_of(db, model, new_id)}")
            setattr(profile, attr, new_id)
    if event.to_grade_id and profile.grade_id != event.to_grade_id:
        changes.append(f"Grade: {_name_of(db, HrGrade, profile.grade_id, 'code') or '—'} → {_name_of(db, HrGrade, event.to_grade_id, 'code')}")
        profile.grade_id = event.to_grade_id
    profile.updated_by_id = actor.id

    old_user = {"department": user.department, "designation": user.designation, "branch_id": user.branch_id,
                "reporting_manager_id": user.reporting_manager_id}
    if event.to_manager_id and user.reporting_manager_id != event.to_manager_id:
        changes.append(f"Reporting manager: {_name_of(db, User, user.reporting_manager_id) or '—'} → {_name_of(db, User, event.to_manager_id)}")
        rerouted = reroute_pending_requests(db, user.id, user.reporting_manager_id, event.to_manager_id, actor)
        user.reporting_manager_id = event.to_manager_id
        if rerouted:
            changes.append(f"{len(rerouted)} pending request(s) moved to the new manager: {', '.join(rerouted)}")
    apply_org_fields(db, user, profile)
    new_user = {"department": user.department, "designation": user.designation, "branch_id": user.branch_id,
                "reporting_manager_id": user.reporting_manager_id}
    if old_user != new_user:
        _audit_user(db, user, f"{EVENT_TYPE_LABELS[event.event_type]} {event.event_no} applied to {user_label(user)}", old_user, new_user, actor)

    cleared = _clear_flags(db, user, payload.clear_head_flags, actor, event)
    if cleared:
        changes.append(f"Approval roles removed: {', '.join(cleared)}")

    conflicts: list[str] = []
    if payload.department_head_slots != "keep" and event.from_department_id:
        dept = db.get(Department, event.from_department_id)
        if dept and user.id in ([dept.head_user_id, dept.secondary_head_user_id] + list(dept.additional_head_user_ids or [])):
            new_head = handover.id if payload.department_head_slots == "reassign" and handover else None
            if new_head and not is_same_unit(db, dept, new_head):
                new_head = None
                changes.append(f"{user_label(handover)} is in another unit, so not made head of {dept.name} — set a head from that unit")
            replace_department_head(dept, user.id, new_head)
            changes.append(
                f"Head of {dept.name}: {user_label(user)} → {user_label(handover)}" if new_head
                else f"Removed {user_label(user)} as head of {dept.name}"
            )
    if payload.reassign_pending_approvals and handover:
        p2p_changes, conflicts = _reassign_p2p(db, user.id, handover, actor, event)
        changes.extend(p2p_changes)
        # Every module's open approval-engine steps → the successor.
        wf_changes, wf_conflicts = hr_approvals_svc.hand_over_engine_steps(
            db, user, handover, actor, f"{EVENT_TYPE_LABELS[event.event_type]} {event.event_no}")
        changes.extend(wf_changes)
        conflicts.extend(wf_conflicts)
    return {"changes": changes, "conflicts": conflicts}


def _cancel_leave_after(db: Session, person_filter, lwd: date, actor: User, event: HrLifecycleEvent, now: datetime) -> list[str]:
    """Approved leave that starts after the last working day can never be taken: cancel it and give the days
    back (balance + attendance), the same as the employee cancelling it before it started. `person_filter`
    selects the leaver's leave rows (by HR record). Returns the cancelled references."""
    from decimal import Decimal

    from app.modules.hr.services.leave import get_or_create_balance, remove_leave_attendance

    out: list[str] = []
    for row in db.query(HrLeaveRequest).filter(person_filter, HrLeaveRequest.status == "approved", HrLeaveRequest.from_date > lwd).all():
        if row.profile_id:
            bal = get_or_create_balance(db, row.profile_id, row.leave_type_id, row.from_date.year, actor.id, lock=True)
            bal.used = max(Decimal("0"), Decimal(bal.used) - Decimal(row.days))
            bal.updated_by_id = actor.id
        remove_leave_attendance(db, row)
        row.status = "cancelled"
        row.cancelled_at = now
        row.decision_remarks = f"Cancelled automatically — starts after the last working day of exit {event.event_no}; balance restored."
        out.append(f"Approved leave {row.request_no} (after last working day)")
    return out


def complete_worker_exit(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """Exit of an HR record without a portal login: no account, approvals or
    assets to deal with — close the record and the person's other open events."""
    profile = _require_event_profile(db, event)
    pending = [i for i in event.items if i.status == "pending"]
    if pending and not payload.force:
        raise HTTPException(
            status_code=409,
            detail=(f"Can't complete the exit yet: {len(pending)} checklist item(s) still pending. Mark them done or not applicable "
                    "— or tick 'Complete anyway' and give the reason."),
        )
    if payload.force and not (payload.force_reason or "").strip():
        raise HTTPException(status_code=400, detail="You chose to complete the exit anyway — write the reason in the remarks box so it's on record.")
    exit_date = event.last_working_day or event.effective_date or date.today()
    old_status = profile.employment_status
    profile.employment_status = "exited"
    profile.date_of_exit = exit_date
    profile.exit_reason = event.exit_reason or event.exit_type
    profile.updated_by_id = actor.id
    changes = [f"Employee record marked exited on {exit_date.strftime('%d-%m-%Y')} (was '{old_status}')"]
    cancelled = _cancel_leave_after(db, HrLeaveRequest.profile_id == profile.id, exit_date, actor, event, _now())
    for other in db.query(HrLifecycleEvent).filter(
        HrLifecycleEvent.profile_id == profile.id, HrLifecycleEvent.id != event.id,
        HrLifecycleEvent.status.in_(("draft", "in_progress", "scheduled")),
    ).all():
        other.status = "cancelled"
        other.cancelled_reason = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"{EVENT_TYPE_LABELS.get(other.event_type, other.event_type)} {other.event_no}")
    if cancelled:
        changes.append(f"{len(cancelled)} other open lifecycle event(s) cancelled: {', '.join(cancelled)}")
    summary: dict[str, Any] = {
        "changes": changes, "conflicts": [], "cancelled_requests": cancelled, "profile_id": profile.id,
        "pending_checklist_items": [i.title for i in pending], "outstanding_assets": [], "warnings": [],
    }
    if payload.force:
        summary["forced"] = True
        summary["force_reason"] = payload.force_reason.strip()
    return summary


def complete_exit(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """The leaver path. Everything happens in the caller's single
    transaction: reassign, cancel, deactivate, revoke, audit, notify."""
    if not event.user_id:
        return complete_worker_exit(db, event, payload, actor)
    user = db.get(User, event.user_id)
    if user.id == actor.id:
        raise HTTPException(status_code=403, detail="You can't complete your own exit. Another HR user has to do it.")
    impact = compute_impact(db, event)

    blockers = impact["blockers"]
    if (blockers["pending_checklist_items"] or blockers["unreturned_assets"]) and not payload.force:
        parts = []
        if blockers["pending_checklist_items"]:
            parts.append(f"{blockers['pending_checklist_items']} checklist item(s) still pending")
        if blockers["unreturned_assets"]:
            codes = ", ".join(a["asset_code"] for a in impact["unreturned_assets"][:5])
            parts.append(f"{blockers['unreturned_assets']} company asset(s) not returned ({codes})")
        raise HTTPException(
            status_code=409,
            detail=(
                f"Can't complete the exit yet: {' and '.join(parts)}. Mark the checklist items done or not applicable and "
                "record the asset returns in HR > Assets — or tick 'Complete anyway' and give the reason."
            ),
        )
    if payload.force and not (payload.force_reason or "").strip():
        raise HTTPException(status_code=400, detail="You chose to complete the exit anyway — write the reason in the remarks box so it's on record.")

    handover_id = payload.handover_to_id or event.handover_to_id
    handover: User | None = None
    if handover_id:
        if handover_id == user.id:
            raise HTTPException(status_code=400, detail="The handover person can't be the leaver themself. Pick their successor or manager.")
        ensure_not_self_handover(actor, handover_id)
        handover = load_active_user(db, handover_id, "handover person")
        event.handover_to_id = handover.id
    if impact["needs_handover"] and not handover:
        parts = []
        for key, label in (
            ("direct_reportees", "direct reportee(s)"), ("departments_headed", "department head slot(s)"),
            ("pending_hr_approvals", "pending HR approval(s)"), ("pending_workflow_approvals", "open approval step(s) in other modules"),
            ("pending_p2p_approvals", "pending P2P approval(s)"),
            ("p2p_buyer_requests", "open PR(s) as purchaser"), ("checklist_items_owned", "checklist task(s) on other events"),
            ("templates_owned", "checklist template(s) as default owner"),
        ):
            if impact[key]:
                parts.append(f"{len(impact[key])} {label}")
        raise HTTPException(
            status_code=400,
            detail=(
                f"{user_label(user)} still holds {', '.join(parts)}. Pick a handover person (successor or manager) so these "
                "can be reassigned, then complete the exit."
            ),
        )

    summary: dict[str, Any] = {"reassigned_to": {"id": handover.id, "name": user_label(handover)} if handover else None}
    changes: list[str] = []
    conflicts: list[str] = []

    # 1. Direct reportees -> handover
    reportee_names = []
    for r in db.query(User).filter(User.reporting_manager_id == user.id, User.id != user.id).all():
        new_mgr = handover.id if handover and handover.id != r.id else None
        _audit_user(db, r, f"Reporting manager of {user_label(r)} changed from leaver {user_label(user)} ({event.event_no})",
                    {"reporting_manager_id": user.id}, {"reporting_manager_id": new_mgr}, actor)
        r.reporting_manager_id = new_mgr
        if r.is_active:
            reportee_names.append(r.name)
            if new_mgr:
                notify_user(db, r.id, "Your reporting manager has changed",
                            f"{user_label(user)} has left. You now report to {user_label(handover)}.",
                            "hr_manager_changed", entity_type=ENTITY_TYPE, entity_id=event.id)
    if reportee_names:
        changes.append(f"{len(reportee_names)} direct reportee(s) now report to {user_label(handover)}")
    summary["reportees"] = reportee_names

    # 2. Department head slots -> handover
    dept_names = []
    headless = []
    for dept, _slots in departments_headed(db, user.id):
        # A head is only handed over within the department's own unit.
        new_head = handover.id if handover and is_same_unit(db, dept, handover.id) else None
        replace_department_head(dept, user.id, new_head)
        (dept_names if new_head else headless).append(dept.name)
    if dept_names:
        changes.append(f"Head of {', '.join(dept_names)} → {user_label(handover)}")
    if headless:
        changes.append(f"Removed as head of {', '.join(headless)} — handover person is in another unit; set a head from that unit")
    summary["departments"] = dept_names

    # 3. HR approvals waiting on the leaver -> handover (or HR queue when the
    #    handover person is the requester — nobody decides their own request)
    hr_moved = []
    for kind, label, q in _pending_hr_approval_queries(db, user.id):
        for row in q.all():
            if handover and row.user_id != handover.id:
                row.approver_id = handover.id
                hr_moved.append(f"{label} {_ref(row)}")
            else:
                row.approver_id = None
                hr_moved.append(f"{label} {_ref(row)} (to the HR queue — the handover person raised it)")
    if hr_moved:
        changes.append(f"{len(hr_moved)} pending HR approval(s) reassigned")
    summary["hr_approvals"] = hr_moved
    #    Every module's open approval-engine steps -> handover (the engine's
    #    reassign_pending; steps on the handover person's own requests stay
    #    and are reported as conflicts).
    wf_changes: list[str] = []
    if handover:
        wf_changes, wf_conflicts = hr_approvals_svc.hand_over_engine_steps(db, user, handover, actor, f"Exit {event.event_no}")
        changes.extend(wf_changes)
        conflicts.extend(wf_conflicts)
    summary["workflow_approvals"] = wf_changes

    # 4. P2P head approvals + buyer queue
    p2p_changes: list[str] = []
    if handover:
        p2p_changes, p2p_conflicts = _reassign_p2p(db, user.id, handover, actor, event)
        conflicts.extend(p2p_conflicts)
        for pr in db.query(P2PRequest).filter(P2PRequest.assigned_buyer_id == user.id, P2PRequest.status.notin_(P2P_CLOSED_STATUSES)).all():
            record_audit(
                db, entity_type="p2p_request", entity_id=pr.id, action="update", module_key=MODULE_KEY,
                summary=f"Purchaser on {pr.p2p_number} reassigned from leaver {user_label(user)} to {user_label(handover)} ({event.event_no})",
                old_value={"assigned_buyer_id": user.id}, new_value={"assigned_buyer_id": handover.id}, user_id=actor.id,
            )
            pr.assigned_buyer_id = handover.id
            p2p_changes.append(f"{pr.p2p_number}: purchaser → {user_label(handover)}")
        # Lines bought by the leaver on open requisitions (line buyers, 2026-10-27).
        for line, pr in (db.query(P2PRequestItem, P2PRequest).join(P2PRequest, P2PRequest.id == P2PRequestItem.p2p_request_id)
                         .filter(P2PRequestItem.buyer_id == user.id, P2PRequest.status.notin_(P2P_CLOSED_STATUSES)).all()):
            record_audit(
                db, entity_type="p2p_request", entity_id=pr.id, action="update", module_key=MODULE_KEY,
                summary=f"Purchaser of line {line.item_name} on {pr.p2p_number} reassigned from leaver {user_label(user)} to {user_label(handover)} ({event.event_no})",
                old_value={"line_id": line.id, "buyer_id": user.id}, new_value={"line_id": line.id, "buyer_id": handover.id}, user_id=actor.id,
            )
            line.buyer_id = handover.id
            p2p_changes.append(f"{pr.p2p_number} line {line.item_name}: purchaser → {user_label(handover)}")
        # RFQs the leaver owns on open requisitions (multi-buyer split): the new buyer must be able to open,
        # chase and award them, so the RFQ's buyer moves with the lines.
        for rfq, pr in (db.query(RFQ, P2PRequest).join(P2PRequest, P2PRequest.id == RFQ.p2p_request_id)
                        .filter(RFQ.buyer_id == user.id, RFQ.status != "cancelled",
                                P2PRequest.status.notin_(P2P_CLOSED_STATUSES)).all()):
            record_audit(
                db, entity_type="p2p_request", entity_id=pr.id, action="update", module_key=MODULE_KEY,
                summary=f"Purchaser of RFQ {rfq.rfq_number} on {pr.p2p_number} reassigned from leaver {user_label(user)} to {user_label(handover)} ({event.event_no})",
                old_value={"rfq_id": rfq.id, "buyer_id": user.id}, new_value={"rfq_id": rfq.id, "buyer_id": handover.id}, user_id=actor.id,
            )
            rfq.buyer_id = handover.id
            p2p_changes.append(f"{pr.p2p_number} RFQ {rfq.rfq_number}: purchaser → {user_label(handover)}")
    if p2p_changes:
        changes.append(f"{len(p2p_changes)} P2P approval/purchaser assignment(s) reassigned")
    summary["p2p"] = p2p_changes

    # 5. Checklist tasks on other events + template default owner
    task_moves = []
    for it in db.query(HrChecklistItem).join(HrLifecycleEvent, HrLifecycleEvent.id == HrChecklistItem.event_id).filter(
        HrChecklistItem.owner_user_id == user.id, HrChecklistItem.status == "pending",
        HrLifecycleEvent.id != event.id, HrLifecycleEvent.status.in_(("draft", "in_progress")),
    ).all():
        it.owner_user_id = handover.id if handover else None
        task_moves.append(it.title)
    for t in db.query(HrChecklistTemplate).filter(HrChecklistTemplate.default_owner_user_id == user.id).all():
        t.default_owner_user_id = handover.id if handover else None
        task_moves.append(f"template: {t.title}")
    if task_moves:
        changes.append(f"{len(task_moves)} checklist task(s)/template(s) handed over")
    summary["checklist_tasks"] = task_moves

    # 6. The leaver's own pending requests -> cancelled (their live approval
    #    requests are closed too, so they leave every approver's inbox)
    now = _now()
    cancelled = []
    exit_note = f"Employee exited ({event.event_no})"
    leaver = get_profile(db, user.id)
    for row in db.query(HrLeaveRequest).filter(_of_person(HrLeaveRequest, leaver, user.id), HrLeaveRequest.status == "pending").all():
        hr_approvals_svc.withdraw(db, hr_approvals_svc.LEAVE_ENTITY, row.id, actor, exit_note)
        row.status = "cancelled"
        row.cancelled_at = now
        row.decision_remarks = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"Leave {row.request_no}")
    #    Approved leave that starts after the last working day can never be
    #    taken: cancel it and give the days back (balance + attendance), the
    #    same as the employee cancelling it before it started.
    lwd = event.last_working_day or event.effective_date
    if lwd:
        cancelled += _cancel_leave_after(db, _of_person(HrLeaveRequest, leaver, user.id), lwd, actor, event, now)
    for row in db.query(HrAttendanceRegularization).filter(_of_person(HrAttendanceRegularization, leaver, user.id), HrAttendanceRegularization.status == "pending").all():
        hr_approvals_svc.withdraw(db, hr_approvals_svc.REGULARIZATION_ENTITY, row.id, actor, exit_note)
        row.status = "cancelled"
        row.decision_remarks = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"Regularization {row.request_no}")
    for row in db.query(HrTravelRequest).filter(HrTravelRequest.user_id == user.id, HrTravelRequest.status == "pending").all():
        hr_approvals_svc.withdraw(db, hr_approvals_svc.TRAVEL_ENTITY, row.id, actor, exit_note)
        row.status = "cancelled"
        row.decision_remarks = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"Travel {row.request_no}")
    for row in db.query(HrExpenseClaim).filter(HrExpenseClaim.user_id == user.id, HrExpenseClaim.status == "draft").all():
        row.status = "cancelled"
        row.decision_remarks = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"Claim {row.claim_no}")
    #    Their other open lifecycle events (a pending confirmation, transfer,
    #    promotion) can no longer happen.
    for other in db.query(HrLifecycleEvent).filter(
        HrLifecycleEvent.user_id == user.id, HrLifecycleEvent.id != event.id,
        HrLifecycleEvent.status.in_(("draft", "in_progress")),
    ).all():
        other.status = "cancelled"
        other.cancelled_reason = f"Cancelled automatically — employee exited ({event.event_no})."
        cancelled.append(f"{EVENT_TYPE_LABELS.get(other.event_type, other.event_type)} {other.event_no}")
    if cancelled:
        changes.append(f"{len(cancelled)} of the leaver's own pending request(s) cancelled")
    summary["cancelled_requests"] = cancelled

    # 7. Approval role flags off
    cleared = _clear_flags(db, user, list(ROLE_FLAG_LABELS), actor, event)
    if cleared:
        changes.append(f"Approval roles removed: {', '.join(cleared)}")
    summary["role_flags_cleared"] = cleared

    # 8. Profile -> exited
    profile, _created = _ensure_profile(db, user, actor)
    exit_date = event.last_working_day or event.effective_date or date.today()
    profile.employment_status = "exited"
    profile.date_of_exit = exit_date
    profile.exit_reason = event.exit_reason or event.exit_type
    profile.updated_by_id = actor.id
    handover_lines = list(changes)  # what the handover person now owns (steps 1-7)
    changes.append(f"Employee profile marked exited on {exit_date.strftime('%d-%m-%Y')}")

    # 9. Module access off: roles, extra Permission Matrix grants, legacy
    #    apps/ERP ids and the admin role. Otherwise a rehire (complete_joining
    #    re-activates the account) or an admin re-activation silently restores
    #    the old access.
    old_access = {
        "assigned_apps": _held_modules(user),
        "roles": sorted(r.name for r in user.roles or []),
        "granular_permissions": list(user.granular_permissions or []),
        "erp_permissions": list(user.erp_permissions or []),
        "role": user.role,
    }
    user.roles = []
    user.assigned_apps = []
    user.granular_permissions = []
    user.erp_permissions = []
    user.invalidate_permissions()
    if user.role == "admin":
        user.role = "user"
    new_access = {"assigned_apps": [], "roles": [], "granular_permissions": [], "erp_permissions": [], "role": user.role}
    if old_access != new_access:
        _audit_user(db, user, f"Module access of {user_label(user)} removed on exit {event.event_no}", old_access, new_access, actor)
        grants = len(old_access["roles"]) + len(old_access["granular_permissions"]) + len(old_access["erp_permissions"])
        line = f"Module access removed: {', '.join(old_access['assigned_apps']) or 'no apps'}; {grants} permission grant(s) cleared"
        if old_access["roles"]:
            line += f" (roles: {', '.join(old_access['roles'])})"
        if old_access["role"] == "admin":
            line += "; admin role removed"
        changes.append(line)
    summary["access_removed"] = old_access

    # 10. Account off + every session revoked
    was_active = user.is_active
    user.is_active = False
    revoked = revoke_user_sessions(db, user.id)
    _audit_user(db, user, f"Portal account of {user_label(user)} deactivated on exit {event.event_no}; {revoked} session(s) revoked",
                {"is_active": was_active}, {"is_active": False, "sessions_revoked": revoked}, actor)
    changes.append(f"Portal account deactivated and {revoked} signed-in session(s) revoked")
    summary["sessions_revoked"] = revoked

    summary["outstanding_assets"] = [f"{a['asset_code']} {a['name']}" for a in impact["unreturned_assets"]]
    summary["pending_checklist_items"] = [i["title"] for i in impact["pending_checklist_items"]]
    if payload.force:
        summary["forced"] = True
        summary["force_reason"] = payload.force_reason.strip()
    summary["warnings"] = impact["warnings"]

    if handover:
        notify_user(
            db, handover.id, title=f"Handover from {user_label(user)}",
            message=(
                f"{user_label(user)} has exited ({event.event_no}). You now own: "
                + ("; ".join(handover_lines) if handover_lines else "nothing further")
                + ". Review your P2P and HR approval queues."
            ),
            notification_type="hr_exit_handover", entity_type=ENTITY_TYPE, entity_id=event.id,
        )
    return {"changes": changes, "conflicts": conflicts, **summary}


SCHEDULABLE_TYPES = ("transfer", "promotion", "confirmation")


def _today() -> date:
    from app.modules.hr.services.calendar import today_ist

    return today_ist()


def schedule_event(db: Session, event: HrLifecycleEvent, payload, actor: User) -> dict:
    """PA40 effective dating: a transfer / promotion / confirmation completed
    before its effective date is SCHEDULED, not applied. The daily job
    (tasks/hr_lifecycle_apply.py) applies it on the date with the same
    completion options HR chose now."""
    if event.event_type in ("transfer", "promotion"):
        if not any((event.to_department_id, event.to_branch_id, event.to_designation_id, event.to_grade_id, event.to_manager_id)):
            raise HTTPException(
                status_code=400,
                detail="Nothing to apply — set at least one of the new department, plant, designation, grade or reporting manager on this event, then complete it.",
            )
        validate_refs(db, department_id=event.to_department_id, branch_id=event.to_branch_id, designation_id=event.to_designation_id,
                      grade_id=event.to_grade_id, manager_id=event.to_manager_id, subject_user_id=event.user_id, actor=actor)
        validate_department_plant(db, event.to_department_id, event.to_branch_id, event_profile(db, event),
                                  db.get(User, event.user_id) if event.user_id else None)
        same_person = (HrLifecycleEvent.user_id == event.user_id) if event.user_id else (HrLifecycleEvent.profile_id == event.profile_id)
        other = db.query(HrLifecycleEvent).filter(
            same_person, HrLifecycleEvent.id != event.id,
            HrLifecycleEvent.event_type.in_(("transfer", "promotion")), HrLifecycleEvent.status == "scheduled",
        ).first()
        if other:
            raise HTTPException(
                status_code=409,
                detail=(f"{subject_name(db, event)} already has {other.event_no} scheduled for "
                        f"{other.effective_date.strftime('%d-%m-%Y') if other.effective_date else '—'}. Two moves can't wait on "
                        "the same person — cancel one, or apply it now first."),
            )
    data = payload.model_dump(mode="json") if hasattr(payload, "model_dump") else dict(payload or {})
    event.status = "scheduled"
    event.completion_summary = {
        "scheduled": True, "scheduled_payload": data, "scheduled_by_id": actor.id, "scheduled_on": _today().isoformat(),
        "changes": [f"Scheduled — applies automatically on {event.effective_date.strftime('%d-%m-%Y')}"],
    }
    record_audit(
        db, entity_type=ENTITY_TYPE, entity_id=event.id, action="scheduled", module_key=MODULE_KEY,
        summary=f"{EVENT_TYPE_LABELS[event.event_type]} {event.event_no} for {subject_name(db, event)} scheduled for "
                f"{event.effective_date.strftime('%d-%m-%Y')} (applies on that date)",
        user_id=actor.id,
    )
    return {"scheduled": True, "effective_date": event.effective_date.isoformat(), "changes": event.completion_summary["changes"]}


def complete_event(db: Session, event: HrLifecycleEvent, payload, actor: User, *, apply_scheduled: bool = False) -> dict:
    if event.status in ("completed", "cancelled"):
        raise HTTPException(status_code=409, detail=f"{event.event_no} is already {event.status}. Start a new event if something else needs to change.")
    if event.status == "scheduled" and not apply_scheduled:
        raise HTTPException(
            status_code=409,
            detail=(f"{event.event_no} is already scheduled for {event.effective_date.strftime('%d-%m-%Y') if event.effective_date else '—'} "
                    "and applies automatically that day. Use 'Apply now' (with a reason) to apply it early, or cancel it."),
        )
    if event.status == "draft":
        raise HTTPException(status_code=409, detail=f"{event.event_no} is still a draft. Start it (set it to In progress) before completing it.")
    if event.event_type != "joining" and not event.user_id and not event.profile_id:
        raise HTTPException(status_code=400, detail=f"{event.event_no} has no employee on it. Cancel it and raise a new one for the right employee.")
    if event.user_id and event.user_id == actor.id:
        raise HTTPException(status_code=403, detail="You can't complete a lifecycle event about yourself. Another HR user has to do it.")
    if event.event_type != "joining" and (event.user_id or event.profile_id):
        # Another event (e.g. the exit) may have closed the employment while
        # this one was open: a leaver can't be confirmed, moved or exited again.
        prof = event_profile(db, event)
        if prof is not None and prof.employment_status == "exited":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"{subject_name(db, event)} has already exited, so this {EVENT_TYPE_LABELS[event.event_type].lower()} "
                    f"can't be completed. Cancel {event.event_no}; to bring them back, raise a joining event (rehire)."
                ),
            )

    if (not apply_scheduled and event.event_type in SCHEDULABLE_TYPES and event.effective_date
            and event.effective_date > _today()):
        return schedule_event(db, event, payload, actor)

    # PA30 time slice: values before the action (None = no profile yet).
    from app.modules.hr.services import assignments as asg

    subject = db.get(User, event.user_id) if event.user_id else None
    before = asg.current_values(subject, get_profile(db, subject.id)) if subject and get_profile(db, subject.id) else None

    if event.event_type == "joining":
        result = complete_joining(db, event, payload, actor)
    elif event.event_type == "confirmation":
        result = complete_confirmation(db, event, payload, actor)
    elif event.event_type in ("transfer", "promotion"):
        result = complete_move(db, event, payload, actor)
    elif event.event_type == "exit":
        result = complete_exit(db, event, payload, actor)
    else:  # pragma: no cover — validated on create
        raise HTTPException(status_code=400, detail=f"Unknown event type '{event.event_type}'.")

    if subject is not None and event.event_type in ("joining", "transfer", "promotion"):
        db.flush()
        asg.sync_from_profile(
            db, subject, before, asg.current_values(subject, get_profile(db, subject.id)),
            valid_from=event.effective_date or _today(), source=event.event_type, actor_id=actor.id, event_id=event.id,
            reason=f"{EVENT_TYPE_LABELS[event.event_type]} {event.event_no}",
        )
    elif subject is not None and event.event_type == "exit":
        asg.close_on_exit(db, subject.id, event.last_working_day or event.effective_date or _today())
    if apply_scheduled and isinstance(event.completion_summary, dict):
        result["scheduled_by_id"] = event.completion_summary.get("scheduled_by_id")
        result["scheduled_on"] = event.completion_summary.get("scheduled_on")
    if payload.remarks:
        event.remarks = f"{event.remarks}\n{payload.remarks}".strip() if event.remarks else payload.remarks
    result["completed_on"] = date.today().isoformat()
    result["completed_by"] = user_label(actor)
    event.status = "completed"
    event.completed_by_id = actor.id
    event.completed_at = _now()
    event.completion_summary = result

    record_audit(
        db, entity_type=ENTITY_TYPE, entity_id=event.id, action="completed", module_key=MODULE_KEY,
        summary=f"{EVENT_TYPE_LABELS[event.event_type]} {event.event_no} completed for {subject_name(db, event)}: "
                + ("; ".join(result.get("changes", [])) or "no changes"),
        new_value=result, user_id=actor.id,
    )
    broadcast_notification(
        db, title=f"{EVENT_TYPE_LABELS[event.event_type]} completed: {subject_name(db, event)}",
        message=f"{event.event_no} was completed by {user_label(actor)}. " + ("; ".join(result.get("changes", [])[:4])),
        notification_type="hr_lifecycle_completed", entity_type=ENTITY_TYPE, entity_id=event.id,
        exclude_user_id=actor.id, app_name="hr",
    )
    return result
