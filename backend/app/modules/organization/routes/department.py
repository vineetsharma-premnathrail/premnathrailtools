from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.events.security_alerts import ORG_CHANGE, alert_security
from app.db.session import get_db
from app.modules.main.models.user import User
from app.core.permissions import ensure_can_delete, require_tab_action
from app.core.permission_registry import can_view_tab, is_admin_user
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.organization.services.department_membership import (
    members_condition, rename_members, set_user_department,
)
from app.modules.organization.schemas.department import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse, DepartmentMemberResponse, DepartmentAddMemberPayload,
    DepartmentMemberManagerPayload,
)
from app.modules.organization.services.department_heads import head_users_error
from app.modules.organization.services.provisioning import unique_code

router = APIRouter(prefix="/organization/departments", tags=["Organization"])


def _department_reader(user: User = Depends(get_current_user)) -> User:
    """Reading the department list: Organization › Department or Branches
    viewers (the Plant pages list a plant's departments), Users viewers (a
    user's plant assignment picks a department), plus Store users —
    the material-return form uses it as a picker (cross-module lookup)."""
    if (can_view_tab(user, "organization", "department") or can_view_tab(user, "organization", "branches")
            or can_view_tab(user, "organization", "users") or "store" in user.get_apps()):
        return user
    raise HTTPException(
        status_code=403,
        detail="You don't have 'View' permission on Organization › Department. "
               "Ask an admin to add it to one of your roles in Organization › Role & Permissions.",
    )


def _user_names(db: Session, ids) -> str:
    names = dict(db.query(User.id, User.name).filter(User.id.in_(list(ids))).all()) if ids else {}
    return ", ".join((names.get(i) or f"user {i}") for i in ids) or "nobody"


def _all_head_ids(dept: Department) -> list[int]:
    ids = [dept.head_user_id, dept.secondary_head_user_id, *(dept.additional_head_user_ids or [])]
    return [i for i in ids if i]


def _refuse_self_as_head(actor: User, new_ids: list[int], old_ids: list[int] | None = None) -> None:
    """A non-admin may not newly name themselves a department head: heads are
    the approvers of 'Department head' stages, so Department 'Edit' would
    otherwise be a way to approve your own documents. Admins keep full power."""
    if is_admin_user(actor) or actor.id not in new_ids or actor.id in (old_ids or []):
        return
    raise HTTPException(
        status_code=403,
        detail="You cannot make yourself the head of a department - ask an admin or another user with Organization "
               "> Department 'Edit' to do it.",
    )


def _member_responses(db: Session, users: list[User], head_ids: set[int]) -> list[DepartmentMemberResponse]:
    manager_ids = {u.reporting_manager_id for u in users if u.reporting_manager_id}
    names = dict(db.query(User.id, User.name).filter(User.id.in_(manager_ids)).all()) if manager_ids else {}
    return [
        DepartmentMemberResponse(
            id=u.id, name=u.name, email=u.email, designation=u.designation, is_head=u.id in head_ids,
            reporting_manager_id=u.reporting_manager_id, reporting_manager_name=names.get(u.reporting_manager_id),
        )
        for u in users
    ]


def _to_response(dept: Department, db: Session) -> DepartmentResponse:
    branch = db.query(Branch).filter(Branch.id == dept.branch_id).first() if dept.branch_id else None
    head_ids = _all_head_ids(dept)
    heads = db.query(User).filter(User.id.in_(head_ids)).all() if head_ids else []
    heads_by_id = {h.id: h for h in heads}
    head_names = [heads_by_id[i].name for i in head_ids if i in heads_by_id]
    return DepartmentResponse.model_validate(dept).model_copy(
        update={
            "branch_name": branch.name if branch else None,
            "head_user_name": " / ".join(head_names) if head_names else None,
        }
    )


@router.get("", response_model=list[DepartmentResponse])
async def list_departments(
    branch_id: int | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(_department_reader),
):
    query = db.query(Department)
    if branch_id is not None:
        query = query.filter(Department.branch_id == branch_id)
    departments = query.order_by(Department.name.asc()).all()
    return [_to_response(d, db) for d in departments]


def _sync_hr_profile(db: Session, user: User, department: Department | None) -> None:
    """Keep the HR employee profile (the owner of department / plant once it
    exists) on the same department as the User row. Without this the next HR
    profile save mirrors the OLD department back onto the user
    (hr/services/employee_sync.apply_org_fields), silently undoing this change."""
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    profile = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == user.id).first()
    if profile is None:
        return
    profile.department_id = department.id if department else None
    if department is not None and department.branch_id:
        profile.branch_id = department.branch_id


@router.post("", response_model=DepartmentResponse)
async def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "create")),
):
    # Department code is just its full name — not a separate abbreviation —
    # deduplicated with a numeric suffix since `code` is globally unique but
    # the same department name can legitimately repeat across branches.
    head_ids = [i for i in [payload.head_user_id, payload.secondary_head_user_id, *(payload.additional_head_user_ids or [])] if i]
    error = head_users_error(db, head_ids)
    if error:
        raise HTTPException(status_code=400, detail=error)
    _refuse_self_as_head(_user, head_ids)
    code = unique_code(db, Department, payload.name.strip())
    department = Department(**payload.model_dump(), code=code)
    db.add(department)
    db.commit()
    db.refresh(department)
    if head_ids:
        alert_security(db, ORG_CHANGE, f"Department '{department.name}' created with heads",
                       f"{_user.name} created department '{department.name}' with head(s): {_user_names(db, head_ids)}.",
                       link="/dashboard/organization/department", actor=_user)
    return _to_response(department, db)


@router.get("/{department_id}/members", response_model=list[DepartmentMemberResponse])
async def list_department_members(
    department_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "view")),
):
    """Users belonging to this department for the tree view — linked by
    User.department_id, or (not linked yet) by the department's name at its
    plant (services/department_membership.py). Every head is included even if
    their own `department` string differs or they are posted in another unit
    (any user may head a department since 2026-11-19, services/department_heads.py)."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    head_ids = set(_all_head_ids(department))
    members = db.query(User).filter(members_condition(department)).order_by(User.name.asc()).all()
    member_ids = {u.id for u in members}
    missing_heads = head_ids - member_ids
    if missing_heads:
        members += db.query(User).filter(User.id.in_(missing_heads)).order_by(User.name.asc()).all()
    return _member_responses(db, members, head_ids)


@router.post("/{department_id}/members", response_model=DepartmentMemberResponse, status_code=201)
async def add_department_member(
    department_id: int,
    payload: DepartmentAddMemberPayload,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "edit")),
):
    """Membership is User.department_id (see list_department_members
    docstring), so "adding" a member here means reassigning that user onto
    this department/branch — the same field HR
    edits from its own module, just also editable by an org admin here."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not is_admin_user(_user):
        # Adding a member moves their plant and department head (approvers of 'Plant head' /
        # 'Department head' stages), so Department 'Edit' must not be a way to pick your own
        # plant or to pull people under yourself.
        if user.id == _user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot move yourself into a department - it changes your plant and who approves "
                       "your documents. Ask an admin or another user with Organization > Department 'Edit' to do it.",
            )
        if _user.id in _all_head_ids(department):
            raise HTTPException(
                status_code=403,
                detail=f"You are a head of department '{department.name}', so you cannot add people to it - you "
                       "would become their department head approver. Ask an admin or another user with "
                       "Organization > Department 'Edit' to add them.",
            )
    before = {"department": user.department, "branch_id": user.branch_id}
    set_user_department(user, department)
    if department.branch_id:
        user.branch_id = department.branch_id
    _sync_hr_profile(db, user, department)
    # Department/Branch edits are audited automatically (app/core/audit.py),
    # but membership lives on the users table, so log it explicitly.
    record_audit(
        db, entity_type="department", entity_id=department.id, action="member_added", module_key="organization",
        summary=f"{user.name or user.email} added to department '{department.name}' (was: {before['department'] or '—'}).",
        old_value=before, new_value={"user_id": user.id, "department": user.department, "branch_id": user.branch_id},
    )
    db.commit()
    db.refresh(user)
    return _member_responses(db, [user], set(_all_head_ids(department)))[0]


def _reporting_loop_error(db: Session, member: User, manager_id: int) -> str | None:
    """Why `manager_id` can't be `member`'s reporting manager, or None."""
    if manager_id == member.id:
        return f"{member.name} can't report to themself. Pick the person they actually report to, or leave it empty."
    manager = db.get(User, manager_id)
    if not manager or not manager.is_active:
        return "That person is not an active user any more. Reload the page and pick someone else."
    chain, cur = [manager], manager
    while cur.reporting_manager_id and len(chain) <= 100:
        if cur.reporting_manager_id == member.id:
            path = " → ".join(u.name for u in chain) + f" → {member.name}"
            return (f"{manager.name} already reports up to {member.name} ({path}), so this would make a loop. "
                    f"Change {manager.name}'s 'Reports to' first, or pick someone else.")
        cur = db.get(User, cur.reporting_manager_id)
        if not cur or cur in chain:
            break
        chain.append(cur)
    return None


@router.put("/{department_id}/members/{user_id}/manager", response_model=DepartmentMemberResponse)
async def set_member_manager(
    department_id: int,
    user_id: int,
    payload: DepartmentMemberManagerPayload,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "edit")),
):
    """Set who a department member reports to (User.reporting_manager_id). This
    is the reporting hierarchy the approval engine's "Requester's reporting
    manager" stage and the task pickers' "my team" rule follow."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    head_ids = set(_all_head_ids(department))
    user = db.query(User).filter(User.id == user_id).first()
    if not user or (user.id not in head_ids and not db.query(User.id).filter(User.id == user_id, members_condition(department)).first()):
        raise HTTPException(
            status_code=404,
            detail=f"This person is not a member of department '{department.name}'. Reload the page — they may have been moved to another department.",
        )
    new_id = payload.reporting_manager_id
    old_id = user.reporting_manager_id
    if new_id == old_id:
        return _member_responses(db, [user], head_ids)[0]
    if not is_admin_user(_user):
        # Reporting managers receive their reports' leave / expense / document approvals,
        # so Department 'Edit' must not let anyone route those to themselves or change their own line.
        if user.id == _user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot change who you report to - ask an admin or another user with "
                       "Organization > Department 'Edit' to change it.",
            )
        if new_id == _user.id:
            raise HTTPException(
                status_code=403,
                detail=f"You cannot make yourself {user.name or user.email}'s reporting manager - their approvals "
                       "would come to you. Ask an admin or another user with Organization > Department 'Edit' to do it.",
            )
    if new_id:
        error = _reporting_loop_error(db, user, new_id)
        if error:
            raise HTTPException(status_code=422, detail=error)
    user.reporting_manager_id = new_id
    names = dict(db.query(User.id, User.name).filter(User.id.in_([i for i in (old_id, new_id) if i])).all())
    record_audit(
        db, entity_type="department", entity_id=department.id, action="member_manager_changed", module_key="organization",
        summary=f"{user.name or user.email} now reports to {names.get(new_id) or 'no one'} (was: {names.get(old_id) or 'no one'}).",
        old_value={"user_id": user.id, "reporting_manager_id": old_id}, new_value={"user_id": user.id, "reporting_manager_id": new_id},
    )
    db.commit()
    db.refresh(user)
    alert_security(db, ORG_CHANGE, f"Reporting manager of {user.name or user.email} changed",
                   f"{_user.name} changed who {user.name or user.email} (department '{department.name}') reports to: "
                   f"{names.get(new_id) or 'no one'} (was: {names.get(old_id) or 'no one'}). Leave and expense approvals follow this.",
                   link="/dashboard/organization/department", actor=_user)
    return _member_responses(db, [user], head_ids)[0]


@router.delete("/{department_id}/members/{user_id}", status_code=204)
async def remove_department_member(
    department_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "edit")),
):
    """Removes membership by clearing the user's department field — does not
    touch head_user_id/secondary_head_user_id/additional_head_user_ids, so a
    head stays a head even if pulled off the plain member list this way."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    user = db.query(User).filter(User.id == user_id, members_condition(department)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User is not a member of this department")
    if user.id == _user.id and not is_admin_user(_user):
        raise HTTPException(
            status_code=403,
            detail="You cannot remove yourself from a department - it changes who approves your documents. "
                   "Ask an admin or another user with Organization > Department 'Edit' to do it.",
        )
    set_user_department(user, None)
    _sync_hr_profile(db, user, None)
    record_audit(
        db, entity_type="department", entity_id=department.id, action="member_removed", module_key="organization",
        summary=f"{user.name or user.email} removed from department '{department.name}'.",
        old_value={"user_id": user.id, "department": department.name}, new_value={"user_id": user.id, "department": None},
    )
    db.commit()


@router.patch("/{department_id}", response_model=DepartmentResponse)
async def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "edit")),
):
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    changes = payload.model_dump(exclude_unset=True)
    old_head_ids = _all_head_ids(department)
    for field, val in changes.items():
        setattr(department, field, val)
    if changes.keys() & {"head_user_id", "secondary_head_user_id", "additional_head_user_ids"}:
        try:
            _refuse_self_as_head(_user, _all_head_ids(department), old_head_ids)
        except HTTPException:
            db.rollback()
            raise
    if "name" in changes:
        rename_members(db, department)
    if changes.keys() & {"branch_id", "head_user_id", "secondary_head_user_id", "additional_head_user_ids"}:
        error = head_users_error(db, _all_head_ids(department))
        if error:
            db.rollback()
            raise HTTPException(status_code=400, detail=error)
    new_head_ids = _all_head_ids(department)
    db.commit()
    db.refresh(department)
    if set(new_head_ids) != set(old_head_ids):
        alert_security(db, ORG_CHANGE, f"Heads of department '{department.name}' changed",
                       f"{_user.name} changed the head(s) of department '{department.name}': {_user_names(db, new_head_ids)} "
                       f"(was: {_user_names(db, old_head_ids)}). Department-head approvals go to the new head(s).",
                       link="/dashboard/organization/department", actor=_user)
    return _to_response(department, db)


@router.delete("/{department_id}", status_code=204)
async def delete_department(
    department_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_tab_action("organization", "department", "delete")),
):
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    ensure_can_delete(_user, department, "organization", "department", what="department")
    member_count = db.query(User).filter(members_condition(department)).count()
    problems = []
    if member_count:
        problems.append(
            f"{member_count} member(s) still belong to it — move them to another department in "
            "Organization > Department > Members"
        )
    head_ids = _all_head_ids(department)
    if head_ids:
        heads = db.query(User).filter(User.id.in_(head_ids)).all()
        names = ", ".join(h.name for h in heads) or f"{len(head_ids)} user(s)"
        problems.append(
            f"{names} {'is' if len(head_ids) == 1 else 'are'} set as head — clear the head fields first"
        )
    if problems:
        raise HTTPException(
            status_code=409,
            detail=f"Can't delete department '{department.name}': {'; '.join(problems)}.",
        )
    in_use = _department_usage(db, department_id)
    if in_use:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Can't delete department '{department.name}' — it is used by {', '.join(in_use)}. "
                "Departments that have been used are kept for history; remove them from those records "
                "or leave the department in place."
            ),
        )
    db.delete(department)
    db.commit()


# Friendly labels for tables that reference departments.id. Any table not
# listed (e.g. a module added later) is still counted, labelled by its name.
_DEPARTMENT_USE_LABELS = {
    "cost_centers": "cost center(s)",
    "branch_user_assignments": "plant user assignment(s)",
    "hr_employee_profiles": "employee profile(s)",
    "hr_designations": "HR designation(s)",
    "hr_lifecycle_events": "employee transfer/lifecycle event(s)",
    "design_documents": "design document(s)",
    "maintenance_assets": "maintenance asset(s)",
    "production_workstations": "production workstation(s)",
    "pm_project_milestones": "project WBS element(s)",
    "store_material_issues": "material issue(s)",
    "store_material_returns": "material return(s)",
}


def _department_usage(db: Session, department_id: int) -> list[str]:
    """'<n> <label>' for every table with rows pointing at this department —
    discovered from the FK metadata so no other module's code is touched."""
    from sqlalchemy import func, inspect as sa_inspect, or_
    from app.db.base import Base

    existing_tables = set(sa_inspect(db.get_bind()).get_table_names())
    cols_by_table: dict[str, list] = {}
    for table in Base.metadata.tables.values():
        if table.name not in existing_tables:
            continue
        for fk in table.foreign_keys:
            if fk.target_fullname == "departments.id":
                cols_by_table.setdefault(table.name, []).append(fk.parent)
    usage = []
    for name in sorted(cols_by_table, key=lambda n: (n not in _DEPARTMENT_USE_LABELS, n)):
        cols = cols_by_table[name]
        n = db.query(func.count()).select_from(cols[0].table).filter(or_(*[c == department_id for c in cols])).scalar()
        if n:
            usage.append(f"{n} {_DEPARTMENT_USE_LABELS.get(name, name.replace('_', ' ') + ' record(s)')}")
    return usage
