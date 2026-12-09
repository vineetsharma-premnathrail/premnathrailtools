"""Main project -> sub projects (owner decision 2026-12-09).

A main project (project_kind 'main', code MP-<year>-NN) groups sub projects (normal
projects, each with its own PEW number, WBS, machine and budget). It carries no work of
its own; its status follows its subs (rollup_main), its progress / dates / budget are
computed on read. Everything about it lives here so the rules are in one place:

  numbering ...... next_main_code, check_main_code
  visibility ..... ensure_visible / scoped (a main is visible to anyone who can see one of its subs)
  attach/detach .. check_parent_for_new_sub, attach_sub, detach_sub
  lifecycle ...... transition_main (activate / hold / resume / close / cancel), rollup_main, rollup_for_sub
  numbers ........ main_values (response fields), subs_rollup (the Overview KPIs)
"""
from __future__ import annotations

import re
from datetime import date

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Query, Session

from app.core.data_scope import ensure_in_scope, scope_filter
from app.modules.main.models.user import User
from app.modules.projects import workflow as wf
from app.modules.projects.events import pm_event
from app.modules.projects.models.milestone import PmProjectMilestone
from app.modules.projects.models.project import PmProject
from app.modules.projects.models.task import PM_TASK_OPEN_STATUSES, PmProjectTask

MAIN_PREFIX = "MP-"
SUB_UPDATE = "pm_sub_project_update"
# A main project takes new subs only while it is open for planning / running work.
ATTACHABLE_MAIN_STATUSES = ("planning", "active")
ATTACHABLE_SUB_STATUSES = ("planning", "active")
_FINISHED_SUB = ("closed", "cancelled")
_DONE_SUB = ("technically_complete", "closed")
_DELIVERED_STAGES = ("delivered", "closed")
_HEALTH_RANK = {"on_track": 0, "at_risk": 1, "delayed": 2}


def _label(status: str) -> str:
    """Status words as the screens show them: planning is "Open"."""
    return "Open" if status == "planning" else wf.PROJECT_STATUS_LABELS.get(status, status)


def _names(subs: list[PmProject], limit: int = 6) -> str:
    codes = sorted(s.project_code for s in subs)
    return ", ".join(codes[:limit]) + (f" and {len(codes) - limit} more" if len(codes) > limit else "")


# ── Numbering ────────────────────────────────────────────────────────────

def next_main_code(db: Session, on: date | None = None) -> str:
    """MP-<year>-NN: the next number of the year (NN restarts each year, two digits minimum).
    An advisory lock (Postgres) keeps two simultaneous creations from sharing one."""
    year = (on or date.today()).year
    prefix = f"{MAIN_PREFIX}{year}-"
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:p))"), {"p": prefix})
    top = 0
    for (code,) in db.query(PmProject.project_code).filter(PmProject.project_code.like(f"{prefix}%")).all():
        m = re.fullmatch(rf"{re.escape(prefix)}(\d+)", (code or "").strip().upper())
        if m:
            top = max(top, int(m.group(1)))
    return f"{prefix}{top + 1:02d}"


def check_main_code(db: Session, code: str | None, exclude_id: int | None = None) -> str:
    """A typed main project number: starts with MP- and is not used yet."""
    code = (code or "").strip().upper()
    if not code.startswith(MAIN_PREFIX) or len(code) <= len(MAIN_PREFIX):
        raise HTTPException(
            status_code=422,
            detail=f"A main project number starts with MP- (for example {next_main_code(db)}). Fix the number, or leave it blank for the next free one.",
        )
    q = db.query(PmProject.id).filter(PmProject.project_code == code)
    if exclude_id is not None:
        q = q.filter(PmProject.id != exclude_id)
    if q.first():
        raise HTTPException(
            status_code=409,
            detail=f"{code} is already used by another project. Type another number or leave it blank for the next free one ({next_main_code(db)}).",
        )
    return code


# ── Reads: subs, visibility ──────────────────────────────────────────────

def subs_of(db: Session, main_id: int) -> list[PmProject]:
    return db.query(PmProject).filter(PmProject.parent_project_id == main_id).order_by(PmProject.project_code).all()


def _subs_scope_expr(db: Session, user: User):
    """SQL filter of the sub projects the user may open (None = no restriction)."""
    return scope_filter(db, user, PmProject)


def sees_a_sub(db: Session, user: User, main_id: int) -> bool:
    expr = _subs_scope_expr(db, user)
    q = db.query(PmProject.id).filter(PmProject.parent_project_id == main_id)
    if expr is not None:
        q = q.filter(expr)
    return q.first() is not None


def ensure_visible(db: Session, user: User, project: PmProject) -> None:
    """ensure_in_scope, plus: a main project is open to anyone who can open one of its subs."""
    try:
        ensure_in_scope(db, user, project)
    except HTTPException:
        if project.project_kind == "main" and sees_a_sub(db, user, project.id):
            return
        raise


def scoped(db: Session, query: Query, user: User) -> Query:
    """apply_scope for the project list: mains of which the user can open a sub are included."""
    expr = _subs_scope_expr(db, user)
    if expr is None:
        return query
    mine_subs = select(PmProject.parent_project_id).where(PmProject.parent_project_id.isnot(None), expr).correlate(None)
    return query.filter(or_(expr, PmProject.id.in_(mine_subs)))


def visible_subs(db: Session, user: User, main_id: int) -> list[PmProject]:
    expr = _subs_scope_expr(db, user)
    q = db.query(PmProject).filter(PmProject.parent_project_id == main_id)
    if expr is not None:
        q = q.filter(expr)
    return q.order_by(PmProject.project_code).all()


# ── Create / validate the parent ─────────────────────────────────────────

NOT_FOUND_MAIN = "Main project not found — it may have been deleted, or you don't have access to it. Pick another main project."


def load_target(db: Session, user: User, main_id: int) -> PmProject:
    """The project a sub is put under: one identical 404 for 'missing' and 'you can't open it', so the
    id of a hidden project can't be probed. Only a visible target goes on to the kind / status checks."""
    target = db.get(PmProject, main_id)
    if target is not None:
        try:
            ensure_visible(db, user, target)
        except HTTPException:
            target = None
    if target is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND_MAIN)
    return target


def get_main_or_error(db: Session, main_id: int) -> PmProject:
    main = db.get(PmProject, main_id)
    if main is None:
        raise HTTPException(status_code=404, detail=f"Main project #{main_id} not found - it may have been deleted. Pick another main project.")
    if main.project_kind != "main":
        raise HTTPException(
            status_code=422,
            detail=f"{main.project_code} {main.name} is a normal project, not a main project - only a main project can have sub projects. "
                   f"Create a main project first and pick that.",
        )
    return main


def _require_is_main(main: PmProject) -> None:
    if main.project_kind != "main":
        raise HTTPException(
            status_code=422,
            detail=f"{main.project_code} {main.name} is a normal project, not a main project - only a main project can have sub projects. "
                   f"Create a main project first and pick that.",
        )


def require_open_main(main: PmProject, what: str) -> None:
    if main.status not in ATTACHABLE_MAIN_STATUSES:
        extra = " Resume it first." if main.status == "on_hold" else ""
        raise HTTPException(
            status_code=409,
            detail=f"Main project {main.project_code} is {_label(main.status)}, so {what}.{extra} "
                   f"Sub projects can only be added to a main project that is Open or Active.",
        )


def require_parent_not_on_hold(db: Session, project: PmProject, action: str) -> None:
    """A sub can't be released while its main project is on hold."""
    if project.parent_project_id:
        main = db.get(PmProject, project.parent_project_id)
        if main is not None and main.status == "on_hold":
            raise HTTPException(
                status_code=409,
                detail=f"Can't {action} {project.project_code}: its main project {main.project_code} is on hold. Resume {main.project_code} first.",
            )


def check_parent_for_new_sub(db: Session, user: User, parent_id: int | None) -> PmProject | None:
    """Validates the main project a NEW sub is created under. None when no parent was given."""
    if not parent_id:
        return None
    main = load_target(db, user, parent_id)
    wf.require_manage(main, user, f"add a sub project to {main.project_code}")
    _require_is_main(main)
    require_open_main(main, "a new sub project can't be added to it")
    return main


def link_new_sub(db: Session, user: User, sub: PmProject, main: PmProject) -> None:
    """Sets the parent on a just-created sub (flushed, not committed) and records it on both."""
    sub.parent_project_id = main.id
    if main.customer_id and not sub.customer_id:
        sub.customer_id = main.customer_id
    wf.audit(db, sub.id, user, "updated", f"Created as a sub project of {main.project_code} {main.name} by {wf.user_label(user)}.",
             subtab_key="overview", field_name="parent_project_id", old_value=None, new_value=str(main.id))
    wf.audit(db, main.id, user, "sub_added", f"Sub project {sub.project_code} {sub.name} created under this main project by {wf.user_label(user)}.",
             subtab_key="overview")
    wf.notify_many(db, [main.project_manager_id], user, "New sub project",
                   f"{wf.user_label(user)} created sub project {sub.project_code} {sub.name} under {main.project_code} {main.name}.",
                   SUB_UPDATE, "pm_project", main.id)
    db.flush()
    rollup_main(db, main, user)


def create_main(db: Session, user: User, payload) -> PmProject:
    """Validates and adds a main project in Open (planning) status (flushed, NOT committed)."""
    from app.core.priority import parse_priority
    from app.modules.crm.models.organization import Organization

    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="Main project name is required - type what this group of projects is called (for example the customer's order or programme).")
    code = check_main_code(db, payload.project_code) if (payload.project_code or "").strip() else next_main_code(db)
    priority = parse_priority(payload.priority)
    if payload.start_date and payload.target_handover_date and payload.target_handover_date < payload.start_date:
        raise HTTPException(status_code=422, detail=f"Target handover date {payload.target_handover_date:%d-%m-%Y} is before the start date {payload.start_date:%d-%m-%Y}. Fix one of the dates.")
    pm_id = payload.project_manager_id or user.id
    pm = db.get(User, pm_id)
    if not pm or not pm.is_active:
        raise HTTPException(status_code=422, detail="The selected program manager doesn't exist or is deactivated. Pick an active user.")
    client = (payload.client_name or "").strip() or None
    customer_id = payload.customer_id
    if customer_id is not None:
        org = db.get(Organization, customer_id)
        if org is None or getattr(org, "is_deleted", False):
            raise HTTPException(status_code=422, detail=f"Customer #{customer_id} doesn't exist or was deleted. Pick the customer again from the list, or leave it blank.")
        client = client or org.name
    main = PmProject(
        project_code=code, project_kind="main", name=name, client_name=client, customer_id=customer_id,
        description=payload.description, project_manager_id=pm_id, start_date=payload.start_date,
        target_handover_date=payload.target_handover_date, priority=priority, status="planning", created_by_id=user.id,
    )
    db.add(main)
    db.flush()
    wf.audit(db, main.id, user, "created", f"Main project {main.project_code} ({main.name}) created by {wf.user_label(user)}.", subtab_key="overview")
    wf.notify_many(db, [main.project_manager_id], user, "You are program manager",
                   f"{wf.user_label(user)} made you program manager of {main.project_code} {main.name}.",
                   "pm_project_manager", "pm_project", main.id)
    return main


# ── Attach / detach ──────────────────────────────────────────────────────

def attach_sub(db: Session, user: User, sub: PmProject, main_id: int) -> PmProject:
    """Puts an existing project under a main project. Returns the main. No commit."""
    # Target first: visible + manageable, else one 404 / 403 that says nothing about hidden projects.
    main = load_target(db, user, main_id)
    wf.require_manage(main, user, f"attach a project to {main.project_code}")
    wf.require_manage(sub, user, f"attach {sub.project_code} to a main project")
    if sub.project_kind == "main":
        raise HTTPException(status_code=422, detail=f"{sub.project_code} is a main project - a main project can't be placed under another main project (one level only). Pick a normal project.")
    _require_is_main(main)
    if sub.parent_project_id:
        cur = db.get(PmProject, sub.parent_project_id)
        raise HTTPException(status_code=409, detail=f"{sub.project_code} already belongs to main project {cur.project_code if cur else '#' + str(sub.parent_project_id)}. Detach it from there first.")
    if sub.status not in ATTACHABLE_SUB_STATUSES:
        raise HTTPException(status_code=409, detail=f"{sub.project_code} is {_label(sub.status)} - only a project that is Open or Active can be attached to a main project.")
    require_open_main(main, f"{sub.project_code} can't be attached to it")
    sub.parent_project_id = main.id
    if main.customer_id and not sub.customer_id:
        sub.customer_id = main.customer_id
    who = wf.user_label(user)
    wf.audit(db, sub.id, user, "updated", f"Attached to main project {main.project_code} {main.name} by {who}.", subtab_key="overview",
             field_name="parent_project_id", old_value=None, new_value=str(main.id))
    wf.audit(db, main.id, user, "sub_added", f"Project {sub.project_code} {sub.name} attached as a sub project by {who}.", subtab_key="overview")
    wf.notify_many(db, [main.project_manager_id], user, "Sub project attached",
                   f"{who} attached {sub.project_code} {sub.name} to {main.project_code} {main.name}.", SUB_UPDATE, "pm_project", main.id)
    db.flush()
    rollup_main(db, main, user)
    return main


def detach_sub(db: Session, user: User, sub: PmProject, reason: str | None) -> PmProject:
    """Takes a sub project out of its main project. Returns the main. No commit."""
    reason = (reason or "").strip()
    if not sub.parent_project_id:
        raise HTTPException(status_code=409, detail=f"{sub.project_code} is not part of a main project, so there is nothing to detach.")
    if not reason:
        raise HTTPException(status_code=422, detail="Give a reason for detaching the sub project from its main project - it is written in both projects' history.")
    main = load_target(db, user, sub.parent_project_id)
    wf.require_manage(sub, user, f"detach {sub.project_code} from its main project")
    wf.require_manage(main, user, f"detach a sub project from {main.project_code}")
    was_held = bool(sub.held_by_parent)
    who = wf.user_label(user)
    sub.parent_project_id = None
    sub.held_by_parent = False
    tail = (f" It stays On hold (it was held because {main.project_code} was on hold) - resume it on its own when work can continue."
            if was_held and sub.status == "on_hold" else "")
    wf.audit(db, sub.id, user, "updated", f"Detached from main project {main.project_code} {main.name} by {who}. Reason: {reason}.{tail}",
             subtab_key="overview", field_name="parent_project_id", old_value=str(main.id), new_value=None)
    wf.audit(db, main.id, user, "sub_removed", f"Sub project {sub.project_code} {sub.name} detached by {who}. Reason: {reason}.", subtab_key="overview")
    wf.notify_many(db, [main.project_manager_id], user, "Sub project detached",
                   f"{who} detached {sub.project_code} {sub.name} from {main.project_code} {main.name}. Reason: {reason}", SUB_UPDATE, "pm_project", main.id)
    db.flush()
    rollup_main(db, main, user)
    return main


# ── Roll-up of the main's status ─────────────────────────────────────────

def rollup_main(db: Session, main: PmProject | None, actor: User | None) -> bool:
    """Brings a main project's status in line with its subs (called after every sub change):
    Planning + a sub released -> Active; every sub technically complete / closed / cancelled
    (and one not cancelled) -> Technically complete; and back to Active when a sub is open again.
    On hold / Closed / Cancelled mains are never moved by their subs. Returns True when it changed."""
    if main is None or main.project_kind != "main" or main.status in ("on_hold", "closed", "cancelled"):
        return False
    db.flush()
    subs = subs_of(db, main.id)
    live = [s for s in subs if s.status != "cancelled"]
    changed = False

    def move(new: str, text_: str) -> None:
        nonlocal changed
        old = main.status
        main.status = new
        changed = True
        if actor is not None:
            wf.audit(db, main.id, actor, "status_changed", text_, subtab_key="overview", field_name="status", old_value=old, new_value=new)

    if main.status == "planning":
        first = next((s for s in live if s.status == "active"), None)
        if first is not None:
            main.released_by_id = actor.id if actor else main.released_by_id
            main.released_at = wf.now()
            move("active", f"Main project {main.project_code}: Open -> Active. Activated because sub project {first.project_code} was released.")
    if main.status == "active":
        if live and all(s.status in _DONE_SUB for s in live):
            main.technically_completed_on = date.today()
            move("technically_complete", f"Main project {main.project_code}: Active -> Technically complete. Every sub project is technically complete, closed or cancelled.")
            wf.notify_many(db, wf.project_owner_ids(db, main), actor, "Main project technically complete",
                           f"{main.project_code} {main.name}: every sub project is technically complete or closed. Close it once the last sub projects are closed.",
                           "pm_project_technically_complete", "pm_project", main.id)
    elif main.status == "technically_complete":
        if not (live and all(s.status in _DONE_SUB for s in live)):
            open_one = next((s for s in live if s.status not in _DONE_SUB), None)
            main.technically_completed_on = None
            move("active", f"Main project {main.project_code}: Technically complete -> Active. Sub project "
                           f"{open_one.project_code if open_one else ''} is open again or a new sub project was attached.")
    return changed


def rollup_for_sub(db: Session, sub: PmProject, actor: User | None) -> bool:
    """Call after any status change of a project: rolls its main project up (no-op without one)."""
    if not sub.parent_project_id:
        return False
    return rollup_main(db, db.get(PmProject, sub.parent_project_id), actor)


# ── Main project lifecycle ───────────────────────────────────────────────

def _open_subs(db: Session, main: PmProject) -> list[PmProject]:
    return [s for s in subs_of(db, main.id) if s.status not in _FINISHED_SUB]


def _work_people(db: Session, project_id: int) -> tuple[list[PmProjectMilestone], list[int]]:
    milestones = db.query(PmProjectMilestone).filter(
        PmProjectMilestone.project_id == project_id, PmProjectMilestone.status.notin_(("achieved", "cancelled"))).all()
    assignees = [t.assignee_id for t in db.query(PmProjectTask).filter(
        PmProjectTask.project_id == project_id, PmProjectTask.status.in_(PM_TASK_OPEN_STATUSES)).all() if t.assignee_id]
    return milestones, assignees


def _tell_sub_people(db: Session, sub: PmProject, actor: User, verb: str, msg: str, ntype: str) -> None:
    open_ms, assignees = _work_people(db, sub.id)
    for m in open_ms:
        wf.notify_department_heads(db, m, actor, f"Project {verb}", msg, ntype)
    wf.notify_many(db, [sub.project_manager_id, *assignees], actor, f"Project {verb}", msg, ntype, "pm_project", sub.id)


def hold_subs(db: Session, main: PmProject, actor: User, reason: str) -> list[PmProject]:
    """Every Active sub goes On hold with held_by_parent; subs already on hold keep their own reason."""
    held = []
    for s in subs_of(db, main.id):
        if s.status != "active":
            continue
        s.status, s.hold_reason, s.held_by_parent = "on_hold", f"Main project {main.project_code} on hold: {reason}", True
        wf.audit(db, s.id, actor, "status_changed",
                 f"Project {s.project_code}: Active -> On hold because its main project {main.project_code} was put on hold by {wf.user_label(actor)}. Reason: {reason}",
                 subtab_key="overview", field_name="status", old_value="active", new_value="on_hold")
        _tell_sub_people(db, s, actor, "put on hold",
                         f"{s.project_code} {s.name} was put ON HOLD because its main project {main.project_code} is on hold. All open tasks are frozen. Reason: {reason}",
                         "pm_project_hold")
        held.append(s)
    return held


def resume_subs(db: Session, main: PmProject, actor: User) -> list[PmProject]:
    """Only the subs held because of the main go back to Active; a sub held for its own reason stays held."""
    back = []
    for s in subs_of(db, main.id):
        if s.status != "on_hold" or not s.held_by_parent:
            continue
        s.status, s.hold_reason, s.held_by_parent = "active", None, False
        wf.audit(db, s.id, actor, "status_changed",
                 f"Project {s.project_code}: On hold -> Active because its main project {main.project_code} was resumed by {wf.user_label(actor)}.",
                 subtab_key="overview", field_name="status", old_value="on_hold", new_value="active")
        _tell_sub_people(db, s, actor, "resumed",
                         f"{s.project_code} {s.name} was RESUMED because its main project {main.project_code} was resumed. Work can continue.",
                         "pm_project_resume")
        back.append(s)
    return back


def transition_main(db: Session, background_tasks: BackgroundTasks | None, main: PmProject, payload, user: User) -> None:
    """activate / hold / resume / close / cancel on a main project (rights are checked by the route). No commit."""
    action = payload.action
    reason = (payload.reason or "").strip() or None
    status = main.status
    label = _label(status)
    actor = wf.user_label(user)
    subs = subs_of(db, main.id)

    def wrong_state(allowed: str):
        raise HTTPException(status_code=409, detail=f"Can't {action} main project {main.project_code}: it is {label}, and this needs it to be {allowed}.")

    def open_sub_error(verb: str, extra: str):
        open_subs = [s for s in subs if s.status not in _FINISHED_SUB]
        raise HTTPException(
            status_code=409,
            detail=f"Can't {verb} main project {main.project_code}: {len(open_subs)} sub project(s) are still open - {_names(open_subs)}. {extra}",
        )

    held: list[PmProject] = []
    resumed: list[PmProject] = []
    if action == "activate":
        if status != "planning":
            wrong_state("Open")
        main.status = "active"
        main.released_by_id, main.released_at = user.id, wf.now()
    elif action == "hold":
        if status != "active":
            wrong_state("Active")
        if not reason:
            raise HTTPException(status_code=422, detail="Give a reason for putting the main project on hold - every sub project that is running will be put on hold with it and shows this reason.")
        main.status, main.hold_reason = "on_hold", reason
        held = hold_subs(db, main, user, reason)
    elif action == "resume":
        if status != "on_hold":
            wrong_state("On hold")
        main.status, main.hold_reason = "active", None
        resumed = resume_subs(db, main, user)
    elif action == "complete":
        raise HTTPException(status_code=409, detail=f"Main project {main.project_code} becomes Technically complete by itself once every sub project is technically complete, closed or cancelled. "
                                                    f"Finish its sub projects instead.")
    elif action == "close":
        if status not in ("planning", "active", "technically_complete"):
            wrong_state("Open, Active or Technically complete")
        if not subs or all(s.status == "cancelled" for s in subs):
            raise HTTPException(status_code=409, detail=f"Main project {main.project_code} has no sub project that was carried out, so there is nothing to close. Cancel it instead, with a reason.")
        if any(s.status not in _FINISHED_SUB for s in subs):
            open_sub_error("close", "Close or cancel each of them first.")
        main.status, main.closure_date, main.closed_by_id = "closed", date.today(), user.id
        main.closure_note = (payload.closure_note or "").strip() or None
        main.lessons_learned = (payload.lessons_learned or "").strip() or None
    elif action == "cancel":
        if status not in ("planning", "active", "on_hold"):
            wrong_state("Open, Active or On hold")
        if not reason:
            raise HTTPException(status_code=422, detail="Give a reason for cancelling the main project.")
        if any(s.status not in _FINISHED_SUB for s in subs):
            open_sub_error("cancel", "Cancel or close each of them first (or detach the ones that should carry on).")
        main.status, main.cancel_reason = "cancelled", reason
        main.closure_date, main.closed_by_id = date.today(), user.id
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action '{action}'. Use one of: activate, hold, resume, close, cancel.")

    if action in ("hold", "resume", "cancel") and status != "planning":
        verb = {"hold": "put ON HOLD", "resume": "RESUMED", "cancel": "CANCELLED"}[action]
        wf.notify_many(db, [main.project_manager_id], user, f"Main project {verb.lower()}",
                       f"{main.project_code} {main.name} was {verb} by {actor}." + (f" Reason: {reason}" if reason else ""),
                       f"pm_project_{action}", "pm_project", main.id)
    event = {"hold": "project_on_hold", "resume": "project_resumed", "cancel": "project_cancelled", "close": "project_closed"}.get(action)
    if event:
        what = {"hold": f"put on hold. Reason: {reason}", "resume": "resumed - work can continue",
                "cancel": f"cancelled. Reason: {reason}", "close": "closed"}[action]
        pm_event(db, background_tasks, event, main,
                 title=f"Main project {main.project_code} {_label(main.status).lower()}",
                 message=f"{main.project_code} {main.name} was {what} (by {actor}).",
                 entity_type="pm_project", entity_id=main.id, actor=user, skip={main.project_manager_id})
    extra = ""
    if held:
        extra = f" {len(held)} sub project(s) put on hold with it: {_names(held)}."
    elif resumed:
        extra = f" {len(resumed)} sub project(s) resumed with it: {_names(resumed)}."
    wf.audit(db, main.id, user, "status_changed",
             f"Main project {main.project_code}: {label} -> {_label(main.status)} by {actor}." + (f" Reason: {reason}" if reason else "") + extra,
             subtab_key="overview", field_name="status", old_value=status, new_value=main.status)
    if action in ("activate", "resume"):
        # e.g. resumed while every sub finished in the meantime -> Technically complete
        db.flush()
        rollup_main(db, main, user)


def sees_main_directly(db: Session, user: User, main: PmProject) -> bool:
    """True when the main passes the user's own data scope (not only through one of its subs)."""
    from app.core.data_scope import in_scope
    return in_scope(db, user, main)


def closure_checks(db: Session, main: PmProject, user: User | None = None) -> list[dict]:
    """The close checklist of a main project: its sub projects. A viewer who sees the main only through
    some of its subs is told the open ones he can open, plus how many more he can't."""
    subs = subs_of(db, main.id)
    open_subs = [s for s in subs if s.status not in _FINISHED_SUB]
    hidden_open = 0
    if user is not None and not sees_main_directly(db, user, main):
        mine = {s.id for s in visible_subs(db, user, main.id)}
        hidden_open = sum(1 for s in open_subs if s.id not in mine)
        open_subs = [s for s in open_subs if s.id in mine]
    more = f" +{hidden_open} you can't open" if hidden_open else ""
    carried = [s for s in subs if s.status != "cancelled"]
    return [
        {"key": "has_subs", "label": "At least one sub project carried out", "ok": bool(carried),
         "detail": None if carried else "The main project has no sub project (or all were cancelled). Add one, or cancel the main project."},
        {"key": "subs_closed", "label": "Every sub project closed or cancelled", "ok": not (open_subs or hidden_open),
         "detail": ("Still open: " + ", ".join(p for p in (_names(open_subs), more.strip()) if p) + ".") if (open_subs or hidden_open) else None},
    ]


def notify_sub_on_hold(db: Session, sub: PmProject, actor: User, reason: str | None) -> None:
    """A sub put on hold for its own reason: bell to the program manager of its main."""
    if not sub.parent_project_id or sub.held_by_parent:
        return
    main = db.get(PmProject, sub.parent_project_id)
    if main is None:
        return
    wf.notify_many(db, [main.project_manager_id], actor, "Sub project put on hold",
                   f"{sub.project_code} {sub.name} (a sub project of {main.project_code} {main.name}) was put ON HOLD by {wf.user_label(actor)}."
                   + (f" Reason: {reason}" if reason else ""), SUB_UPDATE, "pm_project", sub.id)


# ── Numbers shown on the main (computed on read, never stored) ───────────

def _sub_progress(sub: PmProject, rollup: dict) -> int:
    return 100 if sub.status in ("closed", "technically_complete") else int(rollup.get("progress_percent") or 0)


def stage_summary(subs: list[PmProject]) -> str:
    live = [s for s in subs if s.status != "cancelled"]
    if not live:
        return "No sub projects yet"
    done = sum(1 for s in live if (s.lifecycle_stage or "planned") in _DELIVERED_STAGES)
    return f"{done} of {len(live)} delivered"


def main_values(main: PmProject, subs: list[PmProject], rollup_of, department_subs: list[PmProject] | None = None) -> dict:
    """Fields of PmProjectResponse for a main project, from its subs. `rollup_of(sub)` = wf.project_rollup (cached).
    `department_subs`: only these subs' departments are named (a viewer who sees the main through some subs only)."""
    live = [s for s in subs if s.status != "cancelled"]
    rolls = {s.id: rollup_of(s) for s in live}
    progress = round(sum(_sub_progress(s, rolls[s.id]) for s in live) / len(live)) if live else 0
    starts = [s.start_date for s in live if s.start_date]
    targets = [s.target_handover_date for s in live if s.target_handover_date]
    forecasts = [r["forecast_date"] for r in rolls.values() if r.get("forecast_date")]
    health = None
    if main.status in ("active", "on_hold"):
        ranks = [_HEALTH_RANK[r["health"]] for s, r in ((s, rolls[s.id]) for s in live) if r.get("health") in _HEALTH_RANK]
        health = {v: k for k, v in _HEALTH_RANK.items()}[max(ranks)] if ranks else "on_track"
    current: list[str] = []
    named = {s.id for s in department_subs} if department_subs is not None else None
    for sid, r in rolls.items():
        if named is not None and sid not in named:
            continue
        for d in r.get("current_departments") or []:
            if d not in current:
                current.append(d)
    return {
        "progress_percent": progress,
        "milestones_total": sum(r["milestones_total"] for r in rolls.values()),
        "milestones_achieved": sum(r["milestones_achieved"] for r in rolls.values()),
        "next_milestone": None,
        "current_departments": current,
        "forecast_date": max(forecasts) if forecasts else None,
        "health": health,
        "start_date": min(starts) if starts else main.start_date,
        "target_handover_date": max(targets) if targets else main.target_handover_date,
        "lifecycle_stage_label": stage_summary(subs),
    }


def _budget_of(db: Session, sub: PmProject) -> tuple[float, float]:
    if not sub.internal_order_id:
        return 0.0, 0.0
    from app.modules.accounts.services import project_budget
    summary = (project_budget.budget_spend(db, sub.internal_order_id, ledger_detail=False) or {}).get("summary") or {}
    return float(summary.get("budgeted_amount") or 0), float((summary.get("actual_amount") or 0) + (summary.get("commitment_amount") or 0))


def subs_rollup(db: Session, main: PmProject, subs: list[PmProject], rollup_of, visible_ids: set[int] | None = None,
                show_budget: bool = True, direct: bool = True) -> dict:
    """The Overview KPIs of a main project. Budget / spend cover only `visible_ids` when given, and are None when
    `show_budget` is False. `direct` False = the viewer sees the main only through some subs: the open-sub list and the
    departments name only the subs he can open (the rest is a count)."""
    named = None if direct or visible_ids is None else [s for s in subs if s.id in visible_ids]
    vals = main_values(main, subs, rollup_of, named)
    counts: dict[str, int] = {}
    for s in subs:
        counts[s.status] = counts.get(s.status, 0) + 1
    budget = spend = 0.0
    for s in subs if show_budget else []:
        if s.status == "cancelled" or (visible_ids is not None and s.id not in visible_ids):
            continue
        b, sp = _budget_of(db, s)
        budget += b
        spend += sp
    open_all = [s for s in subs if s.status not in _FINISHED_SUB]
    open_shown = open_all if named is None else [s for s in open_all if s.id in visible_ids]
    return {
        "progress_percent": vals["progress_percent"], "start_date": vals["start_date"],
        "target_handover_date": vals["target_handover_date"],
        "budget_total": round(budget, 2) if show_budget else None, "spend_total": round(spend, 2) if show_budget else None,
        "budget_hidden": not show_budget,
        "budget_partial": visible_ids is not None and any(s.id not in visible_ids and s.status != "cancelled" for s in subs),
        "status_counts": counts, "stage_summary": vals["lifecycle_stage_label"],
        "open_sub_codes": sorted(s.project_code for s in open_shown),
        "hidden_open_sub_count": len(open_all) - len(open_shown),
    }
