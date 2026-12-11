from datetime import date

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.admin_override import admin_override
from app.core.priority import PRIORITIES, parse_priority
from app.core.permission_registry import can_view_tab
from app.core.permissions import ensure_can_delete, ensure_feature_action, require_app_access, require_tab_access, require_tab_action
from app.modules.main.routes.auth import get_current_user
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.models.audit_log import AuditLog
from app.modules.organization.models.department import Department
from app.modules.projects.models.project import PmProject, PM_PROJECT_STATUSES
from app.modules.crm.models.inquiry import Inquiry
from app.modules.crm.models.tender import Tender
from app.modules.projects.models.milestone import PmProjectMilestone
from app.modules.projects.models.task import PmProjectTask, PM_TASK_OPEN_STATUSES
from app.modules.projects.schemas.project import (
    PmProjectCreate, PmProjectUpdate, PmProjectTransitionPayload, PmStagePayload, PmProjectResponse, PmClosureResponse,
    PmProjectWithMachineCreate, PmMainProjectCreate, PmMainOption, PmAttachPayload, PmDetachPayload, PmSubsResponse, _clean_ref,
)
from app.modules.erp.models.project import Project as MachineProject
from app.modules.projects.schemas.task import PmCommItem, PmProjectTaskResponse
from app.modules.projects import views, workflow as wf
from app.modules.projects import access as pm_access
from app.modules.projects import closure
from app.modules.projects import record_actions
from app.modules.projects import lifecycle
from app.modules.projects import main_projects
from app.modules.projects.main_guard import assert_workable_project, only_workable
from app.modules.projects.events import pm_event
from app.core.data_scope import apply_scope
import re

from app.core.pew_numbers import next_pew_number, normalise_serial, pew_base, pew_number_taken

# Add New Project takes only the company series: PEW-53, a repeat PEW-64A / PEW-40-A / PEW-40-1 / PEW-34-A1 (owner, 2026-11-23).
_PEW_SERIAL_RE = re.compile(r"^PEW-\d+[A-Z0-9]*(-[A-Z0-9]+)*$")
from app.modules.accounts.services import project_budget

router = APIRouter(
    prefix="/projects", tags=["Project Management"],
    dependencies=[Depends(require_app_access("projects"))],
)

_LIVE_STATUSES = ("planning", "active", "on_hold", "technically_complete")


def _get_or_404(db: Session, project_id: int, user: User | None = None) -> PmProject:
    project = db.get(PmProject, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project #{project_id} not found — it may have been deleted. Go back to All Projects.")
    if user is not None:
        # A main project is also open to anyone who can open one of its sub projects.
        main_projects.ensure_visible(db, user, project)
    return project


def _check_code(db: Session, code: str, exclude_id: int | None = None) -> str:
    code = (code or "").strip().upper()
    if not code:
        raise HTTPException(status_code=422, detail="Project number is required — leave it blank for the next PEW number.")
    if code.startswith(main_projects.MAIN_PREFIX):
        raise HTTPException(status_code=422, detail=f"{code} looks like a main project number - MP- numbers are reserved for main projects. "
                                                    f"Type a PEW number, or leave it blank for the next free one ({next_pew_number(db)}).")
    # One PEW series with the Order Projects (core/pew_numbers.py): clash with either.
    other = pew_number_taken(db, code, exclude_pm_id=exclude_id)
    if other:
        raise HTTPException(status_code=409, detail=f"{code} is already used by {other} - type another number (e.g. {code}A for a repeat) or leave it blank for the next free number {next_pew_number(db)}.")
    return code


def _next_code(db: Session) -> str:
    """Next PEW-<N> (shared with Order Projects and past machines), used when the number is left blank."""
    return next_pew_number(db)


def _check_user(db: Session, user_id: int, label: str) -> User:
    u = db.get(User, user_id)
    if not u or not u.is_active:
        raise HTTPException(status_code=422, detail=f"The selected {label} doesn't exist or is deactivated. Pick an active user.")
    return u


@router.get("/meta")
async def get_project_meta(user: User = Depends(require_app_access("projects"))):
    return {
        "statuses": PM_PROJECT_STATUSES, "priorities": PRIORITIES,
        "lifecycle_stages": lifecycle.stage_options(),
        # All Projects › Create is itself the management grant (an authority
        # grant); Partners and Directors hold that authority by flag.
        "can_create": wf.is_management(user),
    }


# Lookups for the milestone form (Milestones tab) and the milestone team
# picker (MilestoneWorkspace). Kept on the router-level app gate only: they
# list names, not project data, and are needed wherever a team is picked.
@router.get("/lookups/departments")
async def lookup_departments(db: Session = Depends(get_db)):
    """Departments a WBS can be given to, with their heads (who keep
    lead rights on every WBS of their department)."""
    out = []
    for d in db.query(Department).order_by(Department.name).all():
        head_ids = wf.department_head_ids(d)
        heads = [wf.user_label(u) for u in db.query(User).filter(User.id.in_(head_ids)).all()] if head_ids else []
        out.append({"id": d.id, "name": d.name, "heads": heads, "has_head": bool(heads)})
    return out


@router.get("/lookups/departments/{department_id}/people")
async def lookup_department_people(department_id: int, db: Session = Depends(get_db)):
    """People in a department — offered first when picking a WBS's
    lead and assistants (heads listed first)."""
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=404, detail=f"Department #{department_id} not found")
    heads = wf.department_head_ids(dept)
    ids = wf.department_member_ids(db, dept)
    users = db.query(User).filter(User.id.in_(ids), User.is_active.is_(True)).all() if ids else []
    users.sort(key=lambda u: (u.id not in heads, (u.name or u.email or "").lower()))
    return [{"id": u.id, "name": wf.user_label(u), "email": u.email, "designation": u.designation, "is_head": u.id in heads} for u in users]


@router.get("", response_model=list[PmProjectResponse])
async def list_projects(
    status_filter: str | None = Query(None, alias="status"),
    stage: str | None = Query(None, description="Lifecycle stage key, e.g. manufacturing"),
    priority: str | None = None,
    health: str | None = None,
    search: str | None = None,
    kind: str | None = Query(None, description="main = main projects only, project = normal projects (incl. subs) only; blank = both"),
    parent_id: int | None = Query(None, description="Only the sub projects of this main project"),
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    if kind not in (None, "", "main", "project"):
        raise HTTPException(status_code=422, detail=f"kind '{kind}' is not known - use main (main projects) or project (normal projects), or leave it out for both.")
    # A main project is listed for anyone who can open one of its sub projects.
    query = main_projects.scoped(db, db.query(PmProject), user)
    if kind:
        query = query.filter(PmProject.project_kind == kind)
    if parent_id is not None:
        query = query.filter(PmProject.parent_project_id == parent_id)
    if status_filter:
        query = query.filter(PmProject.status == status_filter)
    if stage:
        query = query.filter(PmProject.lifecycle_stage == lifecycle.validate_stage(stage))
    if priority:
        query = query.filter(PmProject.priority == parse_priority(priority))
    if search:
        like = f"%{search}%"
        query = query.filter(
            (PmProject.name.ilike(like)) | (PmProject.project_code.ilike(like)) | (PmProject.client_name.ilike(like))
            | (PmProject.customer_po_ref.ilike(like)) | (PmProject.sales_order_ref.ilike(like))
        )
    cache = views.names(db)
    projects = query.order_by(PmProject.created_at.desc()).all()
    cache.preload_machines(p.id for p in projects)
    cache.preload_subs(p.id for p in projects if p.project_kind == "main")
    rows = [views.project_response(db, p, user, cache) for p in projects]
    if health:
        rows = [r for r in rows if r.health == health]
    return rows


@router.get("/dashboard")
async def projects_dashboard(db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "dashboard"))):
    """Management view: health of every live project, overdue WBS elements by
    department, WBS elements waiting for acceptance, and blocked tasks."""
    cache = views.names(db)
    today = date.today()
    # Main projects carry no work (no WBS / tasks): their subs are counted instead.
    projects = apply_scope(only_workable(db.query(PmProject)).filter(PmProject.status.in_(_LIVE_STATUSES)), user, PmProject).order_by(PmProject.target_handover_date).all()
    cache.preload_machines(p.id for p in projects)
    summaries = [views.project_response(db, p, user, cache) for p in projects]
    counts = {s: 0 for s in ("planning", "active", "on_hold", "technically_complete", "on_track", "at_risk", "delayed")}
    for s in summaries:
        counts[s.status] = counts.get(s.status, 0) + 1
        if s.health:
            counts[s.health] += 1

    active_ids = [p.id for p in projects if p.status in ("active", "on_hold")]
    milestones = db.query(PmProjectMilestone).filter(
        PmProjectMilestone.project_id.in_(active_ids), PmProjectMilestone.status.notin_(("achieved", "cancelled"))
    ).order_by(PmProjectMilestone.target_date).all() if active_ids else []
    overdue_by_dept: dict[str, list[dict]] = {}
    awaiting = []
    for m in milestones:
        p = cache.project(m.project_id)
        if m.status == "submitted":
            awaiting.append(views.milestone_response(db, m, cache))
        if m.target_date < today:
            overdue_by_dept.setdefault(cache.dept(m.department_id) or "No department", []).append({
                "id": m.id, "title": m.title, "project_id": p.id, "project_code": p.project_code,
                "target_date": m.target_date, "days_overdue": (today - m.target_date).days, "status": m.status,
            })

    blocked = db.query(PmProjectTask).filter(
        PmProjectTask.project_id.in_(active_ids), PmProjectTask.status == "blocked"
    ).all() if active_ids else []
    return {
        "counts": counts,
        "projects": summaries,
        "overdue_by_department": [
            {"department": d, "count": len(rows), "milestones": rows}
            for d, rows in sorted(overdue_by_dept.items(), key=lambda kv: -len(kv[1]))
        ],
        "awaiting_acceptance": awaiting,
        "blocked_tasks": views.task_list(db, blocked, user, cache),
    }


@router.get("/board")
async def department_board(db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "department_board"))):
    """Projects × departments grid: each cell lists that department's
    WBS elements on the project with their status."""
    cache = views.names(db)
    projects = apply_scope(only_workable(db.query(PmProject)).filter(PmProject.status.in_(_LIVE_STATUSES)), user, PmProject).order_by(PmProject.project_code).all()
    pids = [p.id for p in projects]
    milestones = db.query(PmProjectMilestone).filter(
        PmProjectMilestone.project_id.in_(pids), PmProjectMilestone.status != "cancelled"
    ).order_by(PmProjectMilestone.target_date).all() if pids else []
    tasks_by_ms: dict[int, list[PmProjectTask]] = {}
    if milestones:
        for t in db.query(PmProjectTask).filter(PmProjectTask.milestone_id.in_([m.id for m in milestones])).all():
            tasks_by_ms.setdefault(t.milestone_id, []).append(t)
    dept_ids = sorted({m.department_id for m in milestones if m.department_id}, key=lambda d: cache.dept(d) or "")
    cells: dict[int, dict[int, list[dict]]] = {}
    for m in milestones:
        flags = wf.milestone_flags(m, tasks_by_ms.get(m.id, []))
        cells.setdefault(m.project_id, {}).setdefault(m.department_id or 0, []).append({
            "id": m.id, "title": m.title, "status": m.status, "target_date": m.target_date,
            "progress_percent": wf.milestone_progress(m, tasks_by_ms.get(m.id, [])), **flags,
        })
    return {
        "departments": [{"id": d, "name": cache.dept(d)} for d in dept_ids],
        "rows": [
            {
                "project": {"id": p.id, "project_code": p.project_code, "name": p.name, "status": p.status,
                            "target_handover_date": p.target_handover_date},
                "cells": {str(k): v for k, v in cells.get(p.id, {}).items()},
            }
            for p in projects
        ],
    }


@router.get("/budget-options")
async def budget_options(
    project_id: int | None = Query(None, description="The project being edited — its current budget stays listed"),
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    """Finance budgets a project can link to: Open / In progress, not held by another project."""
    keep = None
    if project_id is not None:
        project = _get_or_404(db, project_id, user)
        wf.require_manage(project, user, "link a Finance budget")
        wf.require_management(user, "link or change a project's Finance budget")
        assert_workable_project(db, project.id, "a Finance budget")
        keep = project.internal_order_id
    else:
        wf.require_management(user, "link a Finance budget to a new project")
    return project_budget.budget_options(db, keep_id=keep)


def _linkable_budget(db: Session, internal_order_id: int, keep_id: int | None = None, project_id: int | None = None):
    try:
        return project_budget.check_linkable(db, internal_order_id, keep_id=keep_id, project_id=project_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("", response_model=PmProjectResponse)
async def create_project(
    payload: PmProjectCreate,
    db: Session = Depends(get_db),
    # All Projects › View, plus management authority checked below — All
    # Projects › Create is the MANAGE_GRANT itself, and Partners/Directors
    # hold that authority by flag (they are not given the grant).
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    wf.require_management(user, "create projects")
    project = _add_project(db, user, payload)
    db.commit()
    db.refresh(project)
    return views.project_response(db, project, user)


BUDGET_ON_CREATE_MSG = ("Finance budgets aren't linked when a project is created — create the project first, "
                        "then link a budget later from the project's Overview, if needed.")


def _check_crm_source(db: Session, kind: str | None, source_id: int | None) -> tuple[str | None, int | None, str | None]:
    """The optional CRM source of a new project: ('inquiry' | 'tender', id) that must exist.
    Returns (kind, id, its CRM number) or (None, None, None) when none was given."""
    kind = (kind or "").strip().lower() or None
    if kind is None and source_id is None:
        return None, None, None
    if kind not in ("inquiry", "tender"):
        raise HTTPException(status_code=422, detail="CRM source must be an inquiry or a tender. Pick one from the CRM source list, or leave it blank.")
    if source_id is None:
        raise HTTPException(status_code=422, detail=f"Pick which {kind} is the CRM source, or clear the CRM source field.")
    rec = db.get(Inquiry if kind == "inquiry" else Tender, source_id)
    if rec is None or rec.is_deleted:
        raise HTTPException(status_code=422, detail=f"The CRM {kind} #{source_id} doesn't exist or was deleted. Refresh the list and pick another one, or leave the CRM source blank.")
    return kind, source_id, rec.universal_id


def _add_project(db: Session, user: User, payload) -> PmProject:
    """Validates and adds a Planning project (flushed, NOT committed) — shared by
    create_project and create_project_with_machine so the rules live once.
    `payload` has the PmProjectCreate fields."""
    code = _check_code(db, payload.project_code) if (payload.project_code or "").strip() else _next_code(db)
    for field, label in (("name", "Project name"), ("client_name", "Customer")):
        if not (getattr(payload, field) or "").strip():
            raise HTTPException(status_code=422, detail=f"{label} is required.")
    priority = parse_priority(payload.priority)
    if getattr(payload, "internal_order_id", None) is not None:
        raise HTTPException(status_code=422, detail=BUDGET_ON_CREATE_MSG)
    if payload.start_date and payload.target_handover_date and payload.target_handover_date < payload.start_date:
        raise HTTPException(status_code=422, detail=f"Target handover date {payload.target_handover_date:%d-%m-%Y} is before the start date {payload.start_date:%d-%m-%Y}. Fix one of the dates.")
    pm_id = payload.project_manager_id or user.id
    _check_user(db, pm_id, "project manager")
    source_kind, source_id, source_number = _check_crm_source(db, getattr(payload, "source_kind", None), getattr(payload, "source_id", None))
    # Optional: the new project is a sub project of a main project (must be open, and the user must manage it).
    parent = main_projects.check_parent_for_new_sub(db, user, getattr(payload, "parent_project_id", None))

    project = PmProject(
        project_code=code, name=payload.name.strip(), client_name=payload.client_name.strip(),
        customer_po_ref=payload.customer_po_ref, sales_order_ref=payload.sales_order_ref,
        description=payload.description,
        project_manager_id=pm_id, start_date=payload.start_date,
        target_handover_date=payload.target_handover_date, priority=priority,
        status="planning", created_by_id=user.id, source_kind=source_kind, source_id=source_id,
    )
    db.add(project)
    db.flush()
    wf.audit(db, project.id, user, "created", f"Project {project.project_code} ({project.name}) created by {wf.user_label(user)}.", subtab_key="overview")
    if source_kind:
        wf.audit(db, project.id, user, "updated", f"CRM source {source_kind} {source_number} linked.", subtab_key="overview")
    wf.notify_many(db, [project.project_manager_id], user, "You are project manager",
                   f"{wf.user_label(user)} made you project manager of {project.project_code} {project.name}.",
                   "pm_project_manager", "pm_project", project.id)
    if parent is not None:
        main_projects.link_new_sub(db, user, project, parent)
    # No existing machine can carry this number: _check_code refuses a number held by a machine
    # serial (PEW-34 or PEW-34-A1), and a blank number is highest-used + 1. Machines created later
    # join by number from the machine side (link_machine_by_number).
    return project


@router.post("/with-machine", response_model=PmProjectResponse)
async def create_project_with_machine(
    payload: PmProjectWithMachineCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    # Same authority as create_project; the machine is part of the project, so the
    # separate ERP 'create machines' grant is not needed here.
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    """'Add New Project': registers the machine AND the Project Management
    project in one transaction — any error saves nothing."""
    wf.require_management(user, "create projects")
    m = payload.machine
    client = (payload.client_name or m.client_company or "").strip()
    if not client and payload.parent_project_id:
        # A new sub defaults to the customer of its main project (editable afterwards).
        parent = db.get(PmProject, payload.parent_project_id)
        client = ((parent.client_name if parent is not None and parent.project_kind == "main" else "") or "").strip()
    if not client:
        raise HTTPException(status_code=422, detail="Client company is required — enter it on the Client & Site tab.")
    # The serial number is typed on the form and is also the project number; nothing is
    # numbered automatically any more (owner, 2026-11-23).
    serial = normalise_serial((m.serial_number or "").strip()) or ""
    if not serial:
        raise HTTPException(status_code=422, detail=f"Serial number is required — enter it on the Machine Identity tab (the next free number is {next_pew_number(db)}).")
    if not _PEW_SERIAL_RE.match(serial.upper()) or pew_base(serial) <= 0:
        raise HTTPException(status_code=422, detail=f"Serial number '{serial}' is not a PEW number — use PEW-<number>, e.g. {next_pew_number(db)} "
                                                    "for a new project or PEW-40-A / PEW-40-1 for a repeat of PEW-40. Fix it on the Machine Identity tab.")
    code = (payload.project_code or serial).strip().upper()
    other = pew_number_taken(db, code)
    if other:
        raise HTTPException(status_code=409, detail=f"{code} is already used by {other} — type another serial number on the Machine Identity tab "
                                                    f"(e.g. {code}-A for a repeat of it, or the next free number {next_pew_number(db)}).")
    try:
        po = _clean_ref(payload.customer_po_ref or m.po_number, "Customer PO number is required — enter it on the Timeline & Warranty tab (PO number).")
        # SO number is not asked on the Add New Project form; optional, added later on Overview.
        so = (payload.sales_order_ref or "").strip()[:100] or None
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    pm_payload = PmProjectCreate.model_construct(
        project_code=code, name=payload.name, client_name=client, customer_po_ref=po,
        sales_order_ref=so, description=payload.description, project_manager_id=payload.project_manager_id,
        start_date=payload.start_date, target_handover_date=payload.target_handover_date, priority=payload.priority,
        internal_order_id=payload.internal_order_id, source_kind=payload.source_kind, source_id=payload.source_id,
        parent_project_id=payload.parent_project_id,
    )
    try:
        project = _add_project(db, user, pm_payload)
        values = m.model_dump()
        values["serial_number"] = serial
        if not values.get("client_company"):
            values["client_company"] = client
        if not values.get("po_number"):
            values["po_number"] = po
        values["pm_project_id"] = project.id
        from app.modules.erp.routes.projects import register_machine
        machine = register_machine(db, background_tasks, values, user)
        wf.audit(db, project.id, user, "updated", f"Machine {machine.serial_number} registered with the project.", subtab_key="overview")
        db.commit()
    except Exception:
        db.rollback()  # nothing is saved: neither the project nor the machine
        raise
    db.refresh(project)
    return views.project_response(db, project, user)


@router.post("/main", response_model=PmProjectResponse)
async def create_main_project(
    payload: PmMainProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    """Creates a main project (MP-<year>-NN): an umbrella over sub projects. It carries no work of its
    own - no WBS, tasks, units, machine or budget - and its status, progress and dates follow its subs."""
    wf.require_management(user, "create main projects")
    main = main_projects.create_main(db, user, payload)
    db.commit()
    db.refresh(main)
    return views.project_response(db, main, user)


@router.get("/attachable")
async def attachable_projects(
    search: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    """Normal projects (Open / Active, not yet under a main project) the user may attach to a main project:
    management, or the project's own manager. For the 'Attach existing project' picker."""
    query = apply_scope(db.query(PmProject), user, PmProject).filter(
        PmProject.project_kind == "project", PmProject.parent_project_id.is_(None),
        PmProject.status.in_(main_projects.ATTACHABLE_SUB_STATUSES))
    if not wf.is_management(user):
        query = query.filter(PmProject.project_manager_id == user.id)
    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.filter(PmProject.name.ilike(like) | PmProject.project_code.ilike(like) | PmProject.client_name.ilike(like))
    return [{"id": p.id, "project_code": p.project_code, "name": p.name, "client_name": p.client_name, "status": p.status}
            for p in query.order_by(PmProject.project_code).limit(100).all()]


@router.get("/main-options", response_model=list[PmMainOption])
async def main_project_options(
    search: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("projects", "all_projects")),
):
    """Main projects (Planning / Active) the user may put a project under: management, or the program manager."""
    query = main_projects.scoped(db, db.query(PmProject), user).filter(
        PmProject.project_kind == "main", PmProject.status.in_(main_projects.ATTACHABLE_MAIN_STATUSES))
    if not wf.is_management(user):
        query = query.filter(PmProject.project_manager_id == user.id)
    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.filter(PmProject.name.ilike(like) | PmProject.project_code.ilike(like) | PmProject.client_name.ilike(like))
    return [PmMainOption(id=p.id, project_code=p.project_code, name=p.name, client_name=p.client_name,
                         customer_id=p.customer_id, status=p.status)
            for p in query.order_by(PmProject.project_code).limit(100).all()]


# The project page opens for anyone who can view one of its tabs (owner,
# 2026-11-14: the tick decides) — not only All Projects › View. Data scope
# still decides WHICH projects.
WORKSPACE_TABS = ("all_projects", "overview", "milestones", "documents", "project_history")


def _workspace_reader(user: User = Depends(get_current_user)) -> User:
    if not any(can_view_tab(user, "projects", t) for t in WORKSPACE_TABS):
        raise HTTPException(
            status_code=403,
            detail="You can't open a project page: none of your roles ticks 'View' on Project Management › All Projects, "
                   "Overview, Milestones, Documents or History. Ask an admin to tick one of them in Organization › Role & Permissions.",
        )
    return user


@router.get("/{project_id}", response_model=PmProjectResponse)
async def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(_workspace_reader)):
    return views.project_response(db, _get_or_404(db, project_id, user), user)


@router.get("/{project_id}/subs", response_model=PmSubsResponse)
async def project_subs(project_id: int, db: Session = Depends(get_db), user: User = Depends(_workspace_reader)):
    """The sub projects of a main project the user can open (code order), how many they can't, and the
    numbers rolled up from ALL its subs (budget and spend only from the ones the user can open)."""
    main = _get_or_404(db, project_id, user)
    if main.project_kind != "main":
        raise HTTPException(status_code=422, detail=f"{main.project_code} {main.name} is a normal project, not a main project - only a main project has sub projects. "
                                                    f"Open the main project it belongs to instead.")
    cache = views.names(db)
    subs = main_projects.subs_of(db, main.id)
    visible = main_projects.visible_subs(db, user, main.id)
    cache.preload_machines(s.id for s in visible)
    visible_ids = {s.id for s in visible}
    return PmSubsResponse(
        subs=[views.project_response(db, s, user, cache) for s in visible],
        hidden_sub_count=len(subs) - len(visible),
        rollup=main_projects.subs_rollup(db, main, subs, cache.rollup, visible_ids,
                                         show_budget=can_view_tab(user, "projects", "overview"),
                                         direct=main_projects.sees_main_directly(db, user, main)),
    )


@router.post("/{project_id}/attach", response_model=PmProjectResponse)
async def attach_project(
    project_id: int,
    payload: PmAttachPayload,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("projects", "overview", "edit")),
):
    """Puts an existing project (Planning or Active) under a main project (Planning or Active)."""
    sub = _get_or_404(db, project_id, user)
    main_projects.attach_sub(db, user, sub, payload.parent_project_id)
    db.commit()
    db.refresh(sub)
    return views.project_response(db, sub, user)


@router.post("/{project_id}/detach", response_model=PmProjectResponse)
async def detach_project(
    project_id: int,
    payload: PmDetachPayload,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("projects", "overview", "edit")),
):
    """Takes a sub project out of its main project (reason required; written in both histories)."""
    sub = _get_or_404(db, project_id, user)
    main_projects.detach_sub(db, user, sub, payload.reason)
    db.commit()
    db.refresh(sub)
    return views.project_response(db, sub, user)


@router.patch("/{project_id}", response_model=PmProjectResponse)
async def update_project(
    project_id: int,
    payload: PmProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("projects", "overview", "edit")),  # edited on the workspace Overview tab
):
    project = _get_or_404(db, project_id, user)
    wf.require_manage(project, user, "edit the project")
    updates = payload.model_dump(exclude_unset=True)

    if project.status in ("closed", "cancelled"):
        locked = sorted(set(updates) - {"closure_note", "lessons_learned"})
        if locked:
            raise HTTPException(status_code=409, detail=f"Project {project.project_code} is {wf.PROJECT_STATUS_LABELS[project.status]}; only the closure note and lessons learned can still be edited.")
    if "project_code" in updates:
        if project.status != "planning" and (updates["project_code"] or "").strip().upper() != project.project_code:
            raise HTTPException(status_code=409, detail=f"The project code can only change while the project is in Planning — departments already know it as {project.project_code}.")
        if project.project_kind == "main":
            updates["project_code"] = main_projects.check_main_code(db, updates["project_code"], exclude_id=project.id)
        else:
            updates["project_code"] = _check_code(db, updates["project_code"], exclude_id=project.id)
        if project.project_kind != "main" and updates["project_code"] != project.project_code:
            # The machine registered with the project carries the project number as its
            # serial: it follows the new number (409 if an RRV build froze the serial).
            linked = db.query(MachineProject).filter(
                MachineProject.pm_project_id == project.id, MachineProject.is_deleted == False,  # noqa: E712
            ).order_by(MachineProject.id).first()
            if linked and (linked.serial_number or "").strip().upper() == project.project_code:
                from app.modules.erp.routes.projects import rename_machine_serial
                rename_machine_serial(db, linked, updates["project_code"], user)
                wf.audit(db, project.id, user, "updated", f"Machine serial changed from {project.project_code} to {updates['project_code']} with the project number.", subtab_key="overview")
    for field, label in (("name", "Project name"), ("client_name", "Customer")):
        if field in updates and not (updates[field] or "").strip():
            raise HTTPException(status_code=422, detail=f"{label} can't be empty.")
    if "priority" in updates:
        updates["priority"] = parse_priority(updates["priority"])
    if "project_manager_id" in updates:
        if not updates["project_manager_id"]:
            raise HTTPException(status_code=422, detail=f"A {'main project must have a program manager' if project.project_kind == 'main' else 'project must have a project manager'}.")
        _check_user(db, updates["project_manager_id"], "program manager" if project.project_kind == "main" else "project manager")
    start = updates.get("start_date", project.start_date)
    end = updates.get("target_handover_date", project.target_handover_date)
    if project.project_kind != "main" and (("start_date" in updates and not start) or ("target_handover_date" in updates and not end)):
        raise HTTPException(status_code=422, detail="Start date and target handover date are required.")
    if start and end and end < start:
        raise HTTPException(status_code=422, detail=f"Target handover date {end:%d-%m-%Y} is before the start date {start:%d-%m-%Y}. Fix one of the dates.")
    if "target_handover_date" in updates and end:
        late = db.query(PmProjectMilestone).filter(
            PmProjectMilestone.project_id == project_id, PmProjectMilestone.target_date > end, PmProjectMilestone.status != "cancelled"
        ).order_by(PmProjectMilestone.target_date.desc()).first()
        if late:
            raise HTTPException(status_code=422, detail=f"WBS '{late.title}' is due {late.target_date:%d-%m-%Y}, after the new handover date {end:%d-%m-%Y}. Move that WBS first, or pick a later handover date.")

    # Linked separately (validated + its own audit line), never through the loop below.
    new_io_id = updates.pop("internal_order_id", project.internal_order_id)
    if new_io_id != project.internal_order_id:
        if new_io_id:
            assert_workable_project(db, project.id, "a Finance budget")
        wf.require_management(user, "link or change a project's Finance budget")
        new_io = _linkable_budget(db, new_io_id, keep_id=project.internal_order_id, project_id=project.id) if new_io_id else None
        from app.modules.accounts.models.internal_order import InternalOrder
        old_io = db.get(InternalOrder, project.internal_order_id) if project.internal_order_id else None
        if old_io is not None:
            try:
                project_budget.check_unlinkable(db, old_io)
            except ValueError as e:
                raise HTTPException(status_code=409, detail=str(e))
        text =(f"Finance budget changed from {old_io.code} to {new_io.code} ({new_io.name})" if old_io and new_io
                else f"Finance budget {new_io.code} ({new_io.name}) linked" if new_io
                else f"Finance budget {old_io.code if old_io else ''} unlinked")
        wf.audit(db, project.id, user, "updated", f"{text} by {wf.user_label(user)}.", subtab_key="overview", field_name="internal_order_id",
                 old_value=old_io.code if old_io else None, new_value=new_io.code if new_io else None)
        project.internal_order_id = new_io.id if new_io else None

    old_pm = project.project_manager_id
    for field, val in updates.items():
        old_val = getattr(project, field)
        if value_changed(old_val, val):
            wf.audit(db, project.id, user, "updated", f"{field.replace('_', ' ').capitalize()} changed by {wf.user_label(user)}.",
                     subtab_key="overview", field_name=field,
                     old_value=str(old_val) if old_val is not None else None, new_value=str(val) if val is not None else None)
        setattr(project, field, val)
    if project.project_manager_id != old_pm:
        role = "program manager" if project.project_kind == "main" else "project manager"
        wf.notify_many(db, [project.project_manager_id], user, f"You are {role}",
                       f"{wf.user_label(user)} made you {role} of {project.project_code} {project.name}.",
                       "pm_project_manager", "pm_project", project.id)
    db.commit()
    db.refresh(project)
    return views.project_response(db, project, user)


def _open_work_people(db: Session, project_id: int) -> tuple[list[PmProjectMilestone], list[int]]:
    milestones = db.query(PmProjectMilestone).filter(
        PmProjectMilestone.project_id == project_id, PmProjectMilestone.status.notin_(("achieved", "cancelled"))
    ).all()
    assignees = [t.assignee_id for t in db.query(PmProjectTask).filter(
        PmProjectTask.project_id == project_id, PmProjectTask.status.in_(PM_TASK_OPEN_STATUSES),
    ).all() if t.assignee_id]
    return milestones, assignees


@router.post("/{project_id}/stage", response_model=PmProjectResponse)
async def move_project_stage(
    project_id: int,
    payload: PmStagePayload,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("projects", "overview", "edit")),
):
    """Moves the project's lifecycle stage (Planned to Delivered / Closed, or Cancelled). Forward by any number of
    steps: the project manager or management. Backwards: admin or Partner, with a reason. Cancelled:
    management, with a reason."""
    project = _get_or_404(db, project_id, user)
    wf.require_manage(project, user, "move the project stage")
    assert_workable_project(db, project_id, "a lifecycle stage")
    if project.status in ("closed", "cancelled"):
        raise HTTPException(status_code=409, detail=f"Project {project.project_code} is {wf.PROJECT_STATUS_LABELS[project.status]} — its stage can't change. Reopen it first if work continues.")
    if lifecycle.validate_stage(payload.stage) == "cancelled":
        if not wf.is_management(user):
            raise HTTPException(status_code=403, detail=f"Only management can mark {project.project_code} Cancelled. "
                                                        "Ask your department head or a Director.")
    elif (lifecycle.stage_index(payload.stage) >= lifecycle.stage_index("dispatched")
            and not wf.is_management(user)):
        from app.modules.projects.models.element import PmProjectElement
        waiting = [el.element_no for el in db.query(PmProjectElement).filter(
            PmProjectElement.project_id == project.id, PmProjectElement.status.notin_(("cancelled", "dispatched", "delivered"))).all()]
        if waiting:
            raise HTTPException(status_code=403, detail=f"Units {', '.join(waiting[:5])}{' …' if len(waiting) > 5 else ''} of {project.project_code} are not dispatched yet — "
                                                        f"the stage moves to Dispatched by itself when they ship. Only management can set it earlier.")
    if lifecycle.set_stage(db, project, payload.stage, user, payload.reason):
        db.commit()
        db.refresh(project)
    return views.project_response(db, project, user)


_STATUS_FEATURE = {"hold": "edit", "resume": "edit", "cancel": "cancel", "reopen": "approve"}


def _reopen_project(db: Session, project: PmProject, reason: str | None, user: User) -> None:
    """Closed / Cancelled -> back to where it was (owner, 2026-12-10). Work cancelled together with the
    project comes back to its earlier status; milestones cancelled on their own stay cancelled. No commit."""
    status = project.status
    label = wf.PROJECT_STATUS_LABELS.get(status, status)
    if status not in ("closed", "cancelled"):
        raise HTTPException(status_code=409, detail=f"Can't reopen project {project.project_code}: it is {label}. Only a Closed or Cancelled project is reopened.")
    if not reason:
        raise HTTPException(status_code=422, detail=f"Say why {project.project_code} is reopened — the reason is saved in its history and the project manager is told.")
    if project.parent_project_id:
        parent = db.get(PmProject, project.parent_project_id)
        if parent is not None and parent.status in ("closed", "cancelled"):
            raise HTTPException(status_code=409, detail=f"{project.project_code} belongs to main project {parent.project_code}, which is "
                                                        f"{wf.PROJECT_STATUS_LABELS.get(parent.status, parent.status)}. Reopen {parent.project_code} first.")
    if status == "closed" and project.technically_completed_on and project.project_kind != "main":
        new = "technically_complete"
    else:
        new = "active" if project.released_at else "planning"
    restored = 0
    if status == "cancelled":
        note = f"Project cancelled: {project.cancel_reason}"
        tasks = db.query(PmProjectTask).filter(PmProjectTask.project_id == project.id, PmProjectTask.status == "cancelled",
                                               PmProjectTask.cancel_reason == note).all()
        for t in tasks:
            from app.modules.projects.models.task import PmTaskUpdate
            last = (db.query(PmTaskUpdate).filter(PmTaskUpdate.task_id == t.id, PmTaskUpdate.kind == "status",
                                                  PmTaskUpdate.to_status == "cancelled").order_by(PmTaskUpdate.id.desc()).first())
            back = last.from_status if last and last.from_status in PM_TASK_OPEN_STATUSES else "todo"
            t.cancel_reason = None
            wf.set_task_status(db, t, user, back, f"Project reopened: {reason}")
            restored += 1
        for m in db.query(PmProjectMilestone).filter(PmProjectMilestone.project_id == project.id, PmProjectMilestone.status == "cancelled",
                                                     PmProjectMilestone.cancel_reason == note).all():
            started = any(t.milestone_id == m.id and t.started_at for t in tasks)
            m.status, m.cancel_reason = ("in_progress" if started else "not_started"), None
            restored += 1
    project.status, project.cancel_reason, project.held_by_parent = new, None, False
    project.closure_date, project.closed_by_id = None, None
    project.documents_archived_at, project.documents_archived_by_id = None, None
    actor = wf.user_label(user)
    wf.audit(db, project.id, user, "status_changed",
             f"Project {project.project_code}: {label} → {wf.PROJECT_STATUS_LABELS[new]} — reopened by {actor}. Reason: {reason}"
             + (f" {restored} milestone(s) / task(s) cancelled with the project are open again." if restored else ""),
             subtab_key="overview", field_name="status", old_value=status, new_value=new)
    wf.notify_many(db, wf.project_owner_ids(db, project), user, "Project reopened",
                   f"{project.project_code} {project.name} was reopened by {actor} ({label} → {wf.PROJECT_STATUS_LABELS[new]}). Reason: {reason}",
                   "pm_project_resume", "pm_project", project.id)
    db.flush()
    if project.project_kind == "main":
        main_projects.rollup_main(db, project, user)
    else:
        main_projects.rollup_for_sub(db, project, user)


@router.post("/{project_id}/transition", response_model=PmProjectResponse)
async def transition_project(
    project_id: int,
    payload: PmProjectTransitionPayload,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    # Lifecycle buttons sit in the workspace header above Overview — editing the project.
    user: User = Depends(require_tab_action("projects", "overview", "edit")),
):
    """Moves the project through its lifecycle — one endpoint, one rule
    table, so every allowed move and its checks are in one place."""
    project = _get_or_404(db, project_id, user)
    action = payload.action
    reason = (payload.reason or "").strip() or None
    status = project.status
    label = wf.PROJECT_STATUS_LABELS.get(status, status)
    actor = wf.user_label(user)
    wf.require_manage(project, user, f"{action} the project")
    if action in _STATUS_FEATURE:
        # Hold / resume / cancel / reopen: Overview › "Hold, cancel & reopen the project" (inherits Overview › Edit).
        ensure_feature_action(user, "projects", "overview", "project_status", _STATUS_FEATURE[action])
    if action == "reopen":
        _reopen_project(db, project, reason, user)
        db.commit()
        db.refresh(project)
        return views.project_response(db, project, user)
    if project.project_kind == "main":
        # Main projects have their own rules (hold cascades to the subs, close needs every sub closed ...).
        main_projects.transition_main(db, background_tasks, project, payload, user)
        db.commit()
        db.refresh(project)
        return views.project_response(db, project, user)

    def wrong_state(allowed: str):
        raise HTTPException(status_code=409, detail=f"Can't {action} project {project.project_code}: it is {label}, and this needs it to be {allowed}.")

    milestones = db.query(PmProjectMilestone).filter(PmProjectMilestone.project_id == project_id, PmProjectMilestone.status != "cancelled").all()
    # Collected before any cascade below — it filters on open statuses.
    open_ms, assignees = _open_work_people(db, project_id) if action in ("hold", "resume", "cancel") else ([], [])
    if action == "activate":
        if status != "planning":
            wrong_state("Planning")
        main_projects.require_parent_not_on_hold(db, project, "release")
        if not milestones:
            raise HTTPException(status_code=422, detail="Add at least one department WBS before releasing the project — releasing is what sends WBS elements to the departments.")
        leadless = [m.title for m in milestones if not m.lead_user_id]
        if leadless:
            raise HTTPException(status_code=422, detail=f"No lead is set for: {', '.join(leadless)}. Edit each WBS and pick the person who represents the department — otherwise nobody would plan it.")
        project.status = "active"
        project.released_by_id = user.id
        project.released_at = wf.now()
        for m in sorted(milestones, key=lambda x: (x.sequence, x.id)):
            first = wf.blocking_milestone(db, m) is None
            tail = "Create and assign its tasks." if first else "Plan its tasks now; work starts once the earlier steps are achieved."
            wf.notify_department_heads(
                db, m, user, "New WBS for your department",
                f"{project.project_code} {project.name}: step {m.sequence} '{m.title}' is due {m.target_date:%d-%m-%Y}. You are on it. {tail}",
                "pm_milestone_assigned",
            )
            wf.notify_many(db, wf.assistant_ids(m), user, "You are on a project WBS",
                           f"{project.project_code} {project.name}: you are an assistant on '{m.title}' (due {m.target_date:%d-%m-%Y}). "
                           f"Your lead will give you tasks; you can also add your own.", "pm_milestone_assigned", "pm_milestone", m.id)
    elif action == "hold":
        if status != "active":
            wrong_state("Active")
        if not reason:
            raise HTTPException(status_code=422, detail="Give a reason for putting the project on hold — every department will see it.")
        project.status, project.hold_reason, project.held_by_parent = "on_hold", reason, False
    elif action == "resume":
        if status != "on_hold":
            wrong_state("On hold")
        if project.held_by_parent:
            parent = db.get(PmProject, project.parent_project_id) if project.parent_project_id else None
            code = parent.project_code if parent else "its main project"
            raise HTTPException(status_code=409, detail=f"{project.project_code} is on hold because its main project {code} was put on hold. "
                                                        f"Resume {code} first - this sub project then resumes with it.")
        project.status, project.hold_reason = "active", None
    elif action == "complete":
        if status != "active":
            wrong_state("Active")
        if not milestones:
            raise HTTPException(status_code=409, detail="This project has no WBS elements to achieve.")
        pending = [m.title for m in milestones if m.status != "achieved"]
        if pending:
            raise HTTPException(status_code=409, detail=f"{len(pending)} WBS element(s) are not accepted yet: {', '.join(pending[:5])}. Accept them first (the last one is normally the machine handover).")
        project.status = "technically_complete"
        project.technically_completed_on = date.today()
    elif action == "close":
        # WBS is no longer used in the UI, so an open project closes straight
        # from the closure panel once its checklist is clear.
        if status not in ("planning", "active", "technically_complete"):
            wrong_state("open (Planning, Active or Technically complete)")
        closure.require_closable(db, project)
        note = (payload.closure_note or "").strip()
        if not note:
            raise HTTPException(status_code=422, detail="Add a closure note: final billing, retention released, warranty start and anything still owed to the customer.")
        if not payload.documents_archived:
            raise HTTPException(status_code=422, detail="Confirm that every project document (drawings, reports, certificates) is filed in the Documents tab before closing.")
        project.status = "closed"
        project.held_by_parent = False
        project.closure_date = date.today()
        project.closed_by_id = user.id
        project.closure_note = note
        project.lessons_learned = (payload.lessons_learned or "").strip() or None
        project.documents_archived_at, project.documents_archived_by_id = wf.now(), user.id
    elif action == "cancel":
        if status not in ("planning", "active", "on_hold"):
            wrong_state("Planning, Active or On hold")
        if not reason:
            raise HTTPException(status_code=422, detail="Give a reason for cancelling the project.")
        project.status, project.cancel_reason, project.held_by_parent = "cancelled", reason, False
        project.closure_date, project.closed_by_id = date.today(), user.id
        # Close out open work so milestones and tasks record why they stopped.
        closing_note = f"Project cancelled: {reason}"
        for m in open_ms:
            m.status, m.cancel_reason = "cancelled", closing_note
            wf.audit(db, project_id, user, "milestone_cancelled", f"WBS '{m.title}' cancelled with the project by {actor}. Reason: {reason}")
        for t in db.query(PmProjectTask).filter(
            PmProjectTask.project_id == project_id, PmProjectTask.status.in_(PM_TASK_OPEN_STATUSES),
        ).all():
            t.cancel_reason = closing_note
            wf.set_task_status(db, t, user, "cancelled", closing_note)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action '{action}'. Use one of: activate, hold, resume, complete, close, cancel, reopen.")

    if action in ("hold", "resume", "cancel") and status != "planning":
        verb = {"hold": "put ON HOLD", "resume": "RESUMED", "cancel": "CANCELLED"}[action]
        tail = {"hold": f" All open tasks are frozen. Reason: {reason}", "resume": " Work can continue.", "cancel": f" Stop work on its tasks. Reason: {reason}"}[action]
        msg = f"{project.project_code} {project.name} was {verb} by {actor}.{tail}"
        for m in open_ms:
            wf.notify_department_heads(db, m, user, f"Project {verb.lower()}", msg, f"pm_project_{action}")
        wf.notify_many(db, assignees, user, f"Project {verb.lower()}", msg, f"pm_project_{action}", "pm_project", project.id)

    # Role subscribers (core/events/projects.py); the people on the open work were told above.
    event = {"hold": "project_on_hold", "resume": "project_resumed", "cancel": "project_cancelled", "close": "project_closed"}.get(action)
    if event:
        told = set(assignees) | {i for m in open_ms for i in wf.owner_ids(db, m)} if action in ("hold", "resume", "cancel") and status != "planning" else set()
        what = {"hold": f"put on hold. Reason: {reason}", "resume": "resumed — work can continue",
                "cancel": f"cancelled. Reason: {reason}", "close": "closed"}[action]
        pm_event(db, background_tasks, event, project,
                 title=f"Project {project.project_code} {wf.PROJECT_STATUS_LABELS.get(project.status, project.status).lower()}",
                 message=f"{project.project_code} {project.name} was {what} (by {actor}).",
                 entity_type="pm_project", entity_id=project.id, actor=user, skip=told)
    wf.audit(db, project.id, user, "status_changed",
             f"Project {project.project_code}: {label} → {wf.PROJECT_STATUS_LABELS[project.status]} by {actor}." + (f" Reason: {reason}" if reason else ""),
             subtab_key="overview", field_name="status", old_value=status, new_value=project.status)
    if action == "hold":
        main_projects.notify_sub_on_hold(db, project, user, reason)
    # A sub project's main follows its subs (Planning -> Active, Technically complete, ...).
    db.flush()
    main_projects.rollup_for_sub(db, project, user)
    db.commit()
    db.refresh(project)
    return views.project_response(db, project, user)


@router.get("/{project_id}/budget")
async def project_budget_spend(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "overview"))):
    """The linked Finance budget: budget, committed (open POs), actual (posted vouchers), available."""
    project = _get_or_404(db, project_id, user)
    return project_budget.budget_spend(db, project.internal_order_id, ledger_detail=project_budget.can_see_ledger(user))


@router.get("/{project_id}/closure", response_model=PmClosureResponse)
async def project_closure(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "overview"))):
    """Closure checklist: what still stands between this project and Closed."""
    project = _get_or_404(db, project_id, user)
    if project.project_kind == "main":
        checks = main_projects.closure_checks(db, project, user)
        return {"status": project.status, "can_close": project.status in ("planning", "active", "technically_complete") and all(c["ok"] for c in checks), "checks": checks}
    checks = closure.checklist(db, project)
    ready = project.status in ("planning", "active", "technically_complete") and all(
        c["ok"] for c in checks if c.get("required", True) and c["key"] != "documents_archived")
    return {"status": project.status, "can_close": ready, "checks": checks}


class PmOverridePayload(BaseModel):
    override_reason: str | None = None


def _delete_block(db: Session, project: PmProject, project_id: int) -> None:
    """Raises the normal-user 409 when a project may not simply be deleted (kept as history)."""
    if project.status != "planning":
        raise HTTPException(status_code=409, detail=f"Project {project.project_code} is {wf.PROJECT_STATUS_LABELS.get(project.status, project.status)}. Only projects still in Planning can be deleted; cancel it instead so its history is kept.")
    machine = db.query(MachineProject.serial_number).filter(
        MachineProject.pm_project_id == project_id, MachineProject.is_deleted == False,  # noqa: E712
    ).order_by(MachineProject.id).first()
    if machine:
        raise HTTPException(status_code=409, detail=f"Machine {machine[0]} belongs to this project. Cancel the project instead (its history is kept), or open the machine from the project Overview (Open machine record) and delete it first.")
    if db.query(PmProjectMilestone.id).filter(PmProjectMilestone.project_id == project_id, PmProjectMilestone.status != "cancelled").first():
        raise HTTPException(status_code=409, detail="This project has WBS elements. Delete its WBS elements first, or cancel the project instead.")
    if db.query(PmProjectMilestone.id).filter(PmProjectMilestone.project_id == project_id).first():
        raise HTTPException(status_code=409, detail=f"Project {project.project_code} has cancelled WBS elements, which are kept for history and can't be deleted. Use Cancel project instead.")
    # Department tasks and documents point at the project (no cascade), and
    # they are its work history — a project that has any is cancelled, not deleted.
    n_tasks = db.query(func.count(PmProjectTask.id)).filter(PmProjectTask.project_id == project_id).scalar() or 0
    # R&D tasks given on the project (R&D › R&D Tasks › Project) point at it too.
    from app.modules.rnd.models.project_task import RndProjectTask
    n_tasks += db.query(func.count(RndProjectTask.id)).filter(RndProjectTask.pm_project_id == project_id).scalar() or 0
    from app.modules.projects.models.document import PmProjectDocument
    # Deleted files are tombstones (their SharePoint file is already gone) —
    # they don't block deleting a Planning project and go with it.
    n_docs = db.query(func.count(PmProjectDocument.id)).filter(
        PmProjectDocument.project_id == project_id, PmProjectDocument.is_deleted == False,  # noqa: E712
    ).scalar() or 0
    if n_tasks or n_docs:
        parts = ([f"{n_tasks} task(s)"] if n_tasks else []) + ([f"{n_docs} document(s)"] if n_docs else [])
        raise HTTPException(status_code=409, detail=f"Project {project.project_code} already has {' and '.join(parts)}, which are kept as its history. "
                                                    "Use Cancel project (with a reason) instead of deleting it.")


@router.delete("/{project_id}")
async def delete_project(project_id: int, payload: PmOverridePayload | None = Body(None), db: Session = Depends(get_db),
                         user: User = Depends(require_tab_access("projects", "all_projects"))):
    """Delete a project. Normally only an empty Planning project; anything else is cancelled instead. A portal
    admin may still delete one with a written reason (admin override, 2026-12-10) — but never when another
    module (purchase, store, R&D, design, production, quality, a machine ...) points at it."""
    project = _get_or_404(db, project_id, user)
    ensure_can_delete(user, project, "projects", "all_projects", what="project")
    wf.require_manage(project, user, "delete the project", grant=("all_projects", "delete"))
    if project.project_kind == "main":
        subs = main_projects.subs_of(db, project.id)
        if subs:
            raise HTTPException(status_code=409, detail=f"Main project {project.project_code} has {len(subs)} sub project(s): {', '.join(x.project_code for x in subs[:6])}"
                                                        f"{' ...' if len(subs) > 6 else ''}. Detach or delete them first, or cancel the main project instead so its history is kept.")
    from app.modules.projects.models.document import PmProjectDocument
    override = (payload.override_reason if payload else None) or None
    try:
        _delete_block(db, project, project_id)
    except HTTPException as blocked:
        if not override:
            raise
        reason = admin_override(db, user, reason=override, lock=str(blocked.detail), entity_type="pm_project", entity_id=project.id,
                                module_key="projects", action="delete", summary=f"Project {project.project_code} ({project.name}) deleted",
                                old_value={"status": project.status, "project_code": project.project_code})
        links = record_actions.external_links(db, project.id)
        if links:
            raise HTTPException(status_code=409, detail=f"Project {project.project_code} can't be deleted even by an admin: {'; '.join(links)} "
                                                        "still point at it. Cancel the project instead, or remove those records in their own modules first.")
        files = record_actions.purge_project_work(db, project, user)
        wf.audit(db, project.id, user, "deleted", f"Project {project.project_code} ({project.name}) deleted by {wf.user_label(user)} (admin override). Reason: {reason}",
                 subtab_key="overview")
        db.delete(project)
        db.commit()
        await record_actions.delete_files_after_commit(files)  # only once the delete is safely committed
        return {"message": "Project deleted (admin override)"}
    wf.audit(db, project.id, user, "deleted", f"Project {project.project_code} ({project.name}) deleted by {wf.user_label(user)}.", subtab_key="overview")
    db.query(PmProjectDocument).filter(PmProjectDocument.project_id == project_id, PmProjectDocument.is_deleted == True).delete(synchronize_session=False)  # noqa: E712
    db.delete(project)
    db.commit()
    return {"message": "Project deleted"}


@router.get("/{project_id}/tasks", response_model=list[PmProjectTaskResponse])
async def list_project_tasks(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "milestones"))):
    _get_or_404(db, project_id, user)
    tasks = db.query(PmProjectTask).filter(PmProjectTask.project_id == project_id).order_by(PmProjectTask.due_date, PmProjectTask.id).all()
    return views.task_list(db, tasks, user)


@router.get("/{project_id}/breakdown")
async def project_breakdown(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "milestones"))):
    # Work Breakdown tab has no registry tab of its own — it is the
    # milestones' task tree, so it follows Milestones › View.
    """Project → WBS elements → people → tasks → sub-tasks, files, comments,
    mentions, reasons, history and time, plus each WBS's chat."""
    project = _get_or_404(db, project_id, user)
    milestones = db.query(PmProjectMilestone).filter(PmProjectMilestone.project_id == project_id).all()
    return views.breakdown(db, project, milestones, user)


@router.get("/{project_id}/communications", response_model=list[PmCommItem])
async def project_communications(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_tab_access("projects", "milestones"))):
    # Same access as the Work Breakdown: it is the WBS elements' chat,
    # comments and files, gathered for the project manager.
    """Every department's discussion and every file they sent, newest first."""
    project = _get_or_404(db, project_id, user)
    return views.communications(db, project)


@router.get("/{project_id}/audit")
async def get_project_audit(project_id: int, db: Session = Depends(get_db), _user: User = Depends(require_tab_access("projects", "project_history"))):
    project = _get_or_404(db, project_id, _user)
    logs = db.query(AuditLog).filter(AuditLog.entity_type == "pm_project", AuditLog.entity_id == project_id).order_by(AuditLog.performed_at.desc()).all()
    if project.project_kind == "main" and not main_projects.sees_main_directly(db, _user, project):
        # Seen through some subs only: rows that name other subs (attached / detached / hold and resume cascades /
        # roll-up moves) are left out - they would reveal sub projects the viewer can't open.
        logs = [log for log in logs if log.action not in ("sub_added", "sub_removed")
                and "sub project" not in (log.summary or "").lower()]
    user_map: dict[int, str] = {}
    ids = {log.performed_by_id for log in logs if log.performed_by_id}
    if ids:
        for u in db.query(User).filter(User.id.in_(ids)).all():
            user_map[u.id] = u.name or u.email or f"User #{u.id}"
    return [
        {
            "id": log.id, "action": log.action, "field_name": log.field_name, "old_value": log.old_value,
            "new_value": log.new_value, "summary": log.summary,
            "performed_by": user_map.get(log.performed_by_id, "System") if log.performed_by_id else "System",
            "performed_at": log.performed_at.isoformat() if log.performed_at else None,
        }
        for log in logs
    ]


# History tab lists (store issues, purchases, tasks) — routes/project_history.py
from app.modules.projects.routes import project_history as _project_history_routes  # noqa: E402
from app.utils.value_diff import changed as value_changed
router.include_router(_project_history_routes.router)
