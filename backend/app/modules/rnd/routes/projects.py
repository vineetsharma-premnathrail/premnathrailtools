from app.core.like import like_escape
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core import assignee_rules, visibility
from app.core.priority import parse_priority
from app.core.audit import record_audit
from app.core.permissions import ensure_can_delete, ensure_feature_action, require_app_access, require_tab_access, require_tab_action
from app.db.session import get_db
from app.modules.main.models.user import User
from app.core.data_scope import ensure_can_change
from app.modules.rnd.scope import apply_scope, ensure_in_scope
from app.modules.rnd.models.project import (
    RndProject, RND_PROJECT_TYPES, RND_PROJECT_STATUSES,
)
from app.modules.rnd.models.document import RndDocument
from app.modules.rnd.models.requirement_work import RndRequirementProjectLink
from app.modules.rnd.models.feasibility import (
    RndFeasibilityStudy, RND_FEASIBILITY_RATINGS, RND_FEASIBILITY_RECOMMENDATIONS,
)
from app.modules.rnd.schemas.project import (
    RndProjectCreate, RndProjectUpdate, RndProjectStagePayload, RndProjectResponse, RndProjectDetailResponse,
    RndProjectMember,
)
from app.modules.rnd.services import project_origin
from app.modules.rnd.schemas.feasibility import RndFeasibilityStudyUpdate, RndFeasibilityStudyResponse
from app.modules.accounts.models.internal_order import InternalOrder
from app.modules.accounts.services import project_budget
from app.modules.rnd.internal_order_link import is_auto_order
from app.modules.rnd.service import (
    generate_project_number, hide_costs, check_stage_gate, user_names, STAGE_LABELS,
)

router = APIRouter(
    prefix="/projects", tags=["RnD Projects"],
    dependencies=[Depends(require_app_access("rnd")), Depends(require_tab_access("rnd", "projects"))],
)


_CAN_CREATE = require_tab_action("rnd", "projects", "create")
_CAN_EDIT = require_tab_action("rnd", "projects", "edit")
_CAN_DELETE = require_tab_action("rnd", "projects", "delete")
# Approve is checked inline (not as a route dependency) because it only applies
# to some calls: stage moves into Handover/Closed and Go/No-Go recommendation changes.
_CAN_APPROVE = require_tab_action("rnd", "projects", "approve")
# Role-wise visibility (core/features/rnd.py): origin / reason / priority values a role may pick.
VIS_KEY = "rnd:projects"


def _ensure_vis(user: User, values: dict, current: RndProject | None = None) -> None:
    """Coded values must be ones the user's roles offer; on an existing project only a
    CHANGED value is checked, so an older project stays editable."""
    for field in ("origin", "improvement_reason", "priority"):
        value = values.get(field)
        if field == "priority" and (value or current is None):
            value = parse_priority(value)  # normalised first (any case; blank on create = Standard), then checked
        if field in values and (current is None or value != getattr(current, field)):
            visibility.ensure_option_allowed(user, VIS_KEY, field, value)

# Columns that are NOT NULL on rnd_projects — an explicit null in a PATCH would
# otherwise reach the DB and come back as a raw IntegrityError 500.
_NON_NULLABLE_UPDATE_FIELDS = {
    "project_type": "Project type",
    "priority": "Priority",
    "status": "Status",
    "handover_specs_final": "Handover checklist 'Specs final'",
    "handover_bom_approved": "Handover checklist 'BOM approved'",
    "handover_process_documented": "Handover checklist 'Process documented'",
    "handover_quality_standards": "Handover checklist 'Quality standards'",
}


def _validate_choices(project_type: str | None, priority: str | None, status: str | None) -> None:
    if project_type and project_type not in RND_PROJECT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid project type '{project_type}'. Valid types: {', '.join(RND_PROJECT_TYPES)}.")
    if priority:
        parse_priority(priority)  # 422 "Priority must be Standard or Urgent."
    if status and status not in RND_PROJECT_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status '{status}'. Valid statuses: {', '.join(RND_PROJECT_STATUSES)}.")


def _lead_list(project: RndProject) -> list[int]:
    """Lead ids for a project — falls back to lead_id for rows saved before lead_ids existed."""
    ids = list(project.lead_ids or [])
    return ids or ([project.lead_id] if project.lead_id else [])


def _validate_users(db: Session, lead_ids: list[int] | None, member_ids: list[int] | None) -> None:
    ids = {i for i in [*(lead_ids or []), *(member_ids or [])] if i}
    if not ids:
        return
    found = {u.id for u in db.query(User.id).filter(User.id.in_(ids)).all()}
    missing = ids - found
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"User(s) #{', #'.join(str(m) for m in sorted(missing))} not found — pick the project lead/team again from the list.",
        )


TEAM_RULE_KEY = "rnd:projects.team"  # core/assignee_rules.PICKERS


def _ensure_team_pickable(db: Session, user: User, ids: list[int] | None, previous: list[int] | None = None) -> None:
    """The role's assign-to rule (Role & Permissions › R&D › Prototype / Research ›
    Project lead & team) for every lead / member being ADDED — people already on
    the project stay even if the rule wouldn't let this user pick them now, and
    adding yourself is never refused."""
    added = {i for i in (ids or []) if i} - set(previous or []) - {user.id}
    if not added:
        return
    for u in db.query(User).filter(User.id.in_(added)).order_by(User.id).all():
        assignee_rules.ensure_allowed(db, user, TEAM_RULE_KEY, u)


def _validate_dates(start, target) -> None:
    if start and target and target < start:
        raise HTTPException(status_code=400, detail="Target end date can't be before the start date.")


class _PageLookups:
    """Everything `_to_response` reads besides the project row, fetched once for a whole page
    (user names, linked requirements, internal orders, origin display) so a list does not run
    four queries per project."""

    def __init__(self, db: Session, projects: list[RndProject]):
        ids: list[int] = []
        for p in projects:
            ids += [*_lead_list(p), *(p.team_member_ids or [])]
        self.names = user_names(db, ids)
        self.linked = _linked_requirements_many(db, [p.id for p in projects])
        order_ids = {p.internal_order_id for p in projects if p.internal_order_id}
        self.orders = {o.id: o for o in db.query(InternalOrder).filter(InternalOrder.id.in_(order_ids)).all()} if order_ids else {}
        self.origin = project_origin.display_many(db, projects)


def _to_response(db: Session, project: RndProject, schema=RndProjectResponse, lookups: "_PageLookups | None" = None):
    resp = schema.model_validate(project)
    member_ids = list(project.team_member_ids or [])
    lead_ids = _lead_list(project)
    names = lookups.names if lookups else user_names(db, [*lead_ids, *member_ids])
    resp.lead_ids = lead_ids
    resp.leads = [RndProjectMember(id=i, name=names[i]) for i in lead_ids if i in names]
    resp.lead_name = ", ".join(m.name for m in resp.leads) or None
    resp.team_members = [RndProjectMember(id=i, name=names[i]) for i in member_ids if i in names]
    resp.linked_requirements = lookups.linked.get(project.id, []) if lookups else _linked_requirements(db, project.id)
    if project.internal_order_id:
        io = lookups.orders.get(project.internal_order_id) if lookups else db.get(InternalOrder, project.internal_order_id)
    else:
        io = None
    if io is not None:
        resp.internal_order_code, resp.internal_order_name = io.code, io.name
        if not is_auto_order(io):
            resp.budget_from_finance = True
            resp.budget_amount = io.budgeted_amount
    origin = lookups.origin[project.id] if lookups else project_origin.display(db, project)
    for key, val in origin.items():
        setattr(resp, key, val)
    return resp


def _linked_requirements_many(db: Session, project_ids: list[int]) -> dict[int, list[dict]]:
    """project id -> CRM requirements the R&D head linked to it (R&D › Requirements); two queries
    per source kind however many projects."""
    from app.modules.crm.models.inquiry import Inquiry
    from app.modules.crm.models.tender import Tender
    if not project_ids:
        return {}
    links = (db.query(RndRequirementProjectLink).filter(RndRequirementProjectLink.project_id.in_(project_ids))
             .order_by(RndRequirementProjectLink.id).all())
    records: dict[tuple[str, int], object] = {}
    for source, model in (("inquiry", Inquiry), ("tender", Tender)):
        ids = {k.record_id for k in links if k.source == source}
        if ids:
            for rec in db.query(model).filter(model.id.in_(ids), model.is_deleted == False).all():  # noqa: E712
                records[(source, rec.id)] = rec
    out: dict[int, list[dict]] = {}
    for link in links:
        rec = records.get((link.source, link.record_id))
        if rec:
            out.setdefault(link.project_id, []).append({
                "source": link.source, "record_id": rec.id, "ref": rec.technical_offer_number or rec.universal_id,
                "title": rec.product if link.source == "inquiry" else rec.tender_name})
    return out


def _linked_requirements(db: Session, project_id: int) -> list[dict]:
    """CRM requirements the R&D head linked to this project (R&D › Requirements)."""
    return _linked_requirements_many(db, [project_id]).get(project_id, [])


def _get_or_404(db: Session, project_id: int, user: User | None = None) -> RndProject:
    project = db.query(RndProject).filter(RndProject.is_deleted == False, RndProject.id == project_id).first()  # noqa: E712
    if not project:
        raise HTTPException(status_code=404, detail=f"R&D project #{project_id} not found (it may have been deleted).")
    if user is not None:
        ensure_in_scope(db, user, project)
    return project


@router.get("", response_model=list[RndProjectResponse])
async def list_projects(
    stage: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    priority: str | None = None,
    project_type: str | None = None,
    origin: str | None = Query(None, description="An origin key, or 'not_recorded' for projects saved before origin existed"),
    search: str | None = None,
    limit: int = Query(500, ge=1, le=2000, description="Page size (max 2000)"),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    query = db.query(RndProject).filter(RndProject.is_deleted == False)  # noqa: E712
    query = apply_scope(query, user, RndProject)
    if origin == "not_recorded":
        query = query.filter(RndProject.origin.is_(None))
    elif origin:
        query = query.filter(RndProject.origin == origin)
    if stage:
        query = query.filter(RndProject.stage == stage)
    if status_filter:
        query = query.filter(RndProject.status == status_filter)
    if priority:
        query = query.filter(RndProject.priority == priority)
    if project_type:
        query = query.filter(RndProject.project_type == project_type)
    if search:
        like = f"%{like_escape(search)}%"
        query = query.filter(
            (RndProject.title.ilike(like, escape="\\")) | (RndProject.project_number.ilike(like, escape="\\")) | (RndProject.objective.ilike(like, escape="\\"))
        )
    # Project number ascending (RND-YYYY-NNNN sorts correctly as text); id breaks ties.
    projects = query.order_by(RndProject.project_number.asc(), RndProject.id.asc()).offset(offset).limit(limit).all()
    lookups = _PageLookups(db, projects)
    return [_to_response(db, p, lookups=lookups) for p in projects]


@router.get("/source-options")
async def source_options(
    kind: str = Query(..., description="product | inquiry | tender | quality_complaint | ncr | service_request"),
    q: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    """Picker options for a project's origin: [{id, label, sub}] (max 20), only records the user may see."""
    return project_origin.source_options(db, user, kind, q)


def _linkable_budget(db: Session, internal_order_id: int, keep_id: int | None = None) -> InternalOrder:
    try:
        return project_budget.check_linkable(db, internal_order_id, keep_id=keep_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("/budget-options")
async def budget_options(
    project_id: int | None = Query(None, description="The project being edited — its current budget stays listed"),
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    """Finance budgets a project can link to: Open / In progress, not held by another project."""
    from app.core.permission_registry import can_perform
    if project_id is not None:
        if not can_perform(user, "rnd", "projects", "edit"):
            raise HTTPException(status_code=403, detail="You need R&D › Projects › Edit to change a project's budget. Ask an admin to grant it in Users › Permission Matrix.")
        keep = _get_or_404(db, project_id, user).internal_order_id
        if keep and is_auto_order(db.get(InternalOrder, keep)):
            keep = None  # the order the system opened is not a Finance budget to pick
    else:
        if not can_perform(user, "rnd", "projects", "create"):
            raise HTTPException(status_code=403, detail="You need R&D › Projects › Create to pick a budget for a new project. Ask an admin to grant it in Users › Permission Matrix.")
        keep = None
    return project_budget.budget_options(db, keep_id=keep)


@router.post("", response_model=RndProjectResponse, dependencies=[Depends(_CAN_CREATE)])
async def create_project(
    payload: RndProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="Project title is required.")
    if not payload.objective.strip():
        raise HTTPException(status_code=400, detail="Project objective is required — describe what this R&D project should achieve.")
    _validate_choices(payload.project_type, payload.priority, None)
    visibility.ensure_option_given(user, VIS_KEY, "origin", payload.origin)
    _ensure_vis(user, payload.model_dump(include={"origin", "improvement_reason", "priority"}))
    lead_ids = list(dict.fromkeys(i for i in (payload.lead_ids if payload.lead_ids is not None else [payload.lead_id]) if i))
    _validate_users(db, lead_ids, payload.team_member_ids)
    _ensure_team_pickable(db, user, [*lead_ids, *payload.team_member_ids])
    _validate_dates(payload.start_date, payload.target_end_date)
    origin = project_origin.resolve(db, user, payload.model_dump(include=set(project_origin.ORIGIN_FIELDS)),
                                    creating=True, attachment_count=payload.attachment_count)
    budget = _linkable_budget(db, payload.internal_order_id) if payload.internal_order_id else None

    project = RndProject(
        project_number=generate_project_number(db),
        title=payload.title.strip(),
        priority=parse_priority(payload.priority),
        objective=payload.objective.strip(),
        scope=payload.scope,
        lead_id=lead_ids[0] if lead_ids else None,
        lead_ids=lead_ids,
        team_member_ids=[i for i in dict.fromkeys(payload.team_member_ids) if i not in lead_ids],
        start_date=payload.start_date,
        target_end_date=payload.target_end_date,
        # A linked Finance budget carries its own amount; the typed one is for a project without it.
        budget_amount=None if budget else payload.budget_amount,
        internal_order_id=budget.id if budget else None,
        remarks=payload.remarks,
        stage="initiation",
        status="active",
        created_by_id=user.id,
        **origin,
    )
    db.add(project)
    db.flush()
    project_origin.link_requirement(db, user, project)
    db.commit()
    db.refresh(project)
    return _to_response(db, project)


@router.get("/{project_id}", response_model=RndProjectDetailResponse)
async def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("rnd"))):
    project = _get_or_404(db, project_id, user=user)
    resp = _to_response(db, project, RndProjectDetailResponse)

    study = db.query(RndFeasibilityStudy).filter(RndFeasibilityStudy.project_id == project.id).first()
    resp.has_feasibility = study is not None
    resp.feasibility_recommendation = study.recommendation if study else None
    return resp


@router.patch("/{project_id}", response_model=RndProjectResponse, dependencies=[Depends(_CAN_EDIT)])
async def update_project(project_id: int, payload: RndProjectUpdate, db: Session = Depends(get_db), user: User = Depends(require_app_access("rnd"))):
    project = _get_or_404(db, project_id, user=user)
    ensure_can_change(db, user, project, default="organization", action="edit")
    updates = payload.model_dump(exclude_unset=True)

    for key, label in _NON_NULLABLE_UPDATE_FIELDS.items():
        if key in updates and updates[key] is None:
            raise HTTPException(status_code=400, detail=f"{label} can't be blank — pick a value.")
    if "team_member_ids" in updates and updates["team_member_ids"] is None:
        updates["team_member_ids"] = []

    if "title" in updates and not (updates["title"] or "").strip():
        raise HTTPException(status_code=400, detail="Project title can't be empty.")
    if "objective" in updates and not (updates["objective"] or "").strip():
        raise HTTPException(status_code=400, detail="Project objective can't be empty.")
    _validate_choices(updates.get("project_type"), updates.get("priority"), updates.get("status"))
    _ensure_vis(user, {k: v for k, v in updates.items() if k in ("origin", "improvement_reason", "priority")}, project)
    if updates.get("priority"):
        updates["priority"] = parse_priority(updates["priority"])
    if "lead_ids" in updates:
        updates["lead_ids"] = list(dict.fromkeys(i for i in (updates["lead_ids"] or []) if i))
        updates["lead_id"] = updates["lead_ids"][0] if updates["lead_ids"] else None
    elif "lead_id" in updates:
        updates["lead_ids"] = [updates["lead_id"]] if updates["lead_id"] else []
    _validate_users(db, updates.get("lead_ids"), updates.get("team_member_ids"))
    _ensure_team_pickable(db, user, [*(updates.get("lead_ids") or []), *(updates.get("team_member_ids") or [])],
                          previous=[*_lead_list(project), *(project.team_member_ids or [])])
    _validate_dates(updates.get("start_date", project.start_date), updates.get("target_end_date", project.target_end_date))
    if "team_member_ids" in updates and updates["team_member_ids"] is not None:
        updates["team_member_ids"] = list(dict.fromkeys(updates["team_member_ids"]))
    if project_origin.origin_touched(updates):
        merged = {f: updates.get(f, getattr(project, f)) for f in project_origin.ORIGIN_FIELDS}
        updates.update(project_origin.resolve(db, user, merged, creating=False))
    elif project.origin and "project_type" in updates:
        updates.pop("project_type")  # kept in sync from the origin
    _apply_budget_change(db, project, updates)

    for field, val in updates.items():
        setattr(project, field, val)
    db.flush()
    # Finance's internal order for the project (opened by the first purchase
    # charged to it) follows the project's budget and dates.
    from app.modules.rnd.internal_order_link import sync_internal_order
    sync_internal_order(db, project)
    project_origin.link_requirement(db, user, project)
    db.commit()
    db.refresh(project)
    return _to_response(db, project)


def _apply_budget_change(db: Session, project: RndProject, updates: dict) -> None:
    """Link / switch / unlink the Finance budget (pops internal_order_id from
    `updates`). The typed amount only applies without a Finance budget."""
    current = db.get(InternalOrder, project.internal_order_id) if project.internal_order_id else None
    new_id = updates.pop("internal_order_id", project.internal_order_id)
    if new_id != project.internal_order_id:
        if current is not None:
            try:
                project_budget.check_unlinkable(db, current)
            except ValueError as e:
                raise HTTPException(status_code=409, detail=str(e))
        new_io = _linkable_budget(db, new_id, keep_id=project.internal_order_id) if new_id else None
        project.internal_order_id = new_io.id if new_io else None
        if new_io is not None:
            updates["budget_amount"] = None
        current = new_io
    if current is not None and not is_auto_order(current) and updates.get("budget_amount") is not None:
        raise HTTPException(status_code=422, detail=f"The budget comes from Finance budget {current.code} — ask Finance to change the amount there, or unlink the budget first.")


@router.get("/{project_id}/budget")
async def project_budget_spend(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("rnd"))):
    """Budget, committed (open POs), actual (posted vouchers) and available for the project."""
    project = _get_or_404(db, project_id, user=user)
    if hide_costs(user):  # R&D › Prototype / Research › Budget & costs
        return {"linked": bool(project.internal_order_id), "hidden": True, "summary": None, "commitments": [], "recent_lines": [], "line_count": 0}
    out = project_budget.budget_spend(db, project.internal_order_id, ledger_detail=project_budget.can_see_ledger(user))
    if not out["linked"] and project.budget_amount is not None:
        # Typed amount, nothing charged yet: Finance opens the order on the first purchase.
        out["summary"] = {"budgeted_amount": project.budget_amount, "actual_amount": 0.0, "commitment_amount": 0.0,
                          "available_amount": project.budget_amount, "consumed_pct": 0.0, "code": None, "name": None}
    return out


@router.post("/{project_id}/stage", response_model=RndProjectResponse, dependencies=[Depends(_CAN_EDIT)])
async def change_stage(
    project_id: int,
    payload: RndProjectStagePayload,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    project = _get_or_404(db, project_id, user=user)
    ensure_can_change(db, user, project, default="organization", action="move to another stage")
    ensure_feature_action(user, "rnd", "projects", "status", "edit")
    if payload.stage in ("handover", "closed"):
        _CAN_APPROVE(user)  # moving to Handover/Closed is a sign-off, not a plain edit
    if payload.stage == project.stage:
        raise HTTPException(status_code=400, detail=f"Project is already in the {STAGE_LABELS.get(project.stage, project.stage)} stage.")
    reason = check_stage_gate(db, project, payload.stage)
    if reason:
        raise HTTPException(status_code=400, detail=reason)

    before = project.stage
    project.stage = payload.stage
    record_audit(db, entity_type="rnd_project", entity_id=project.id, action="stage_changed", module_key="rnd",
                 summary=f"{user.name or user.email} moved {project.project_number} from {STAGE_LABELS.get(before, before)} "
                         f"to {STAGE_LABELS.get(payload.stage, payload.stage)}",
                 old_value={"stage": before}, new_value={"stage": payload.stage}, user_id=user.id)
    if payload.stage == "handover" and project.handed_over_at is None:
        project.handed_over_at = datetime.now(timezone.utc)
    if payload.stage == "closed" and project.actual_end_date is None:
        project.actual_end_date = datetime.now(timezone.utc).date()
    db.commit()
    db.refresh(project)
    return _to_response(db, project)


STATUS_LABELS = {"active": "Active", "on_hold": "On hold", "cancelled": "Cancelled"}
MIN_STATUS_REASON = 10


class RndProjectStatusPayload(BaseModel):
    status: str
    reason: str | None = Field(default=None, max_length=2000)


@router.post("/{project_id}/status", response_model=RndProjectResponse, dependencies=[Depends(_CAN_EDIT)])
async def change_status(
    project_id: int,
    payload: RndProjectStatusPayload,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    """Hold / Cancel (with a reason) / Resume a project (owner 2026-12-10). The reason goes to the
    project's Timeline. Cancel needs Prototype / Research › Hold / cancel › Cancel; hold and resume › Edit."""
    project = _get_or_404(db, project_id, user=user)
    target = (payload.status or "").strip()
    if target not in RND_PROJECT_STATUSES:
        raise HTTPException(status_code=422, detail=f"'{payload.status}' isn't a project status. Use Active (resume), On hold or Cancelled.")
    ensure_can_change(db, user, project, default="organization", action="change the status of")
    ensure_feature_action(user, "rnd", "projects", "status", "cancel" if target == "cancelled" else "edit")
    if target == project.status:
        raise HTTPException(status_code=409, detail=f"{project.project_number} is already {STATUS_LABELS[target]} — refresh the page.")
    reason = (payload.reason or "").strip()
    if target != "active" and len(reason) < MIN_STATUS_REASON:
        what = "cancelling" if target == "cancelled" else "putting it on hold"
        raise HTTPException(status_code=422, detail=(
            f"Write why you are {what} {project.project_number} (at least {MIN_STATUS_REASON} characters) — it is shown on the project's Timeline."))
    before = project.status
    project.status = target
    verb = {"on_hold": "put {n} on hold", "cancelled": "cancelled {n}", "active": "resumed {n}"}[target].format(n=project.project_number)
    record_audit(db, entity_type="rnd_project", entity_id=project.id, action=f"status_{target}", module_key="rnd",
                 summary=f"{user.name or user.email} {verb}" + (f": {reason}" if reason else ""),
                 old_value={"status": before}, new_value={"status": target, "reason": reason or None}, user_id=user.id)
    db.commit()
    db.refresh(project)
    return _to_response(db, project)


@router.delete("/{project_id}")
async def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(_CAN_DELETE)):
    project = _get_or_404(db, project_id, user=user)
    ensure_can_change(db, user, project, default="organization", action="delete")
    ensure_can_delete(user, project, "rnd", "projects", what="R&D project")
    doc_count = db.query(func.count(RndDocument.id)).filter(
        RndDocument.project_id == project.id, RndDocument.is_deleted == False  # noqa: E712
    ).scalar() or 0
    if doc_count:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Can't delete {project.project_number}: it still has {doc_count} attachment(s)/document(s). Delete those first — attachments are in the project's Attachments section."
            ),
        )
    # Soft delete — R&D records are retained for audit; the delete itself is
    # logged by app/core/audit.py.
    project.is_deleted = True
    project.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": f"{project.project_number} deleted"}


# ---------------------------------------------------------------------------
# Feasibility study (one per project)
# ---------------------------------------------------------------------------

def _feasibility_response(db: Session, study: RndFeasibilityStudy) -> RndFeasibilityStudyResponse:
    resp = RndFeasibilityStudyResponse.model_validate(study)
    if study.reviewed_by_id:
        resp.reviewed_by_name = user_names(db, [study.reviewed_by_id]).get(study.reviewed_by_id)
    parts = [study.material_cost, study.labour_cost, study.overhead_cost]
    if any(p is not None for p in parts):
        unit = round(sum(p or 0 for p in parts), 2)
        resp.estimated_unit_cost = unit
        if study.target_selling_price:
            resp.estimated_margin_pct = round((study.target_selling_price - unit) / study.target_selling_price * 100, 1)
    return resp


@router.get("/{project_id}/feasibility", response_model=RndFeasibilityStudyResponse | None)
async def get_feasibility(project_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("rnd"))):
    _get_or_404(db, project_id, user=user)
    study = db.query(RndFeasibilityStudy).filter(RndFeasibilityStudy.project_id == project_id).first()
    return _feasibility_response(db, study) if study else None


@router.put("/{project_id}/feasibility", response_model=RndFeasibilityStudyResponse, dependencies=[Depends(_CAN_EDIT)])
async def upsert_feasibility(
    project_id: int,
    payload: RndFeasibilityStudyUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    project = _get_or_404(db, project_id, user=user)
    ensure_can_change(db, user, project, default="organization", action="edit the feasibility study of")
    data = payload.model_dump(exclude_unset=True)
    for key in ("costing_rating", "sourcing_rating", "process_rating", "quality_rating"):
        if data.get(key) and data[key] not in RND_FEASIBILITY_RATINGS:
            raise HTTPException(status_code=400, detail=f"Invalid {key.replace('_', ' ')} '{data[key]}'. Valid ratings: {', '.join(RND_FEASIBILITY_RATINGS)}.")
    if data.get("recommendation") and data["recommendation"] not in RND_FEASIBILITY_RECOMMENDATIONS:
        raise HTTPException(status_code=400, detail=f"Invalid recommendation '{data['recommendation']}'. Valid values: {', '.join(RND_FEASIBILITY_RECOMMENDATIONS)}.")
    for key in ("material_cost", "labour_cost", "overhead_cost", "target_selling_price"):
        if data.get(key) is not None and data[key] < 0:
            raise HTTPException(status_code=400, detail=f"{key.replace('_', ' ').capitalize()} can't be negative.")

    study = db.query(RndFeasibilityStudy).filter(RndFeasibilityStudy.project_id == project_id).first()
    if not study:
        study = RndFeasibilityStudy(project_id=project_id)
        db.add(study)
    previous_recommendation = study.recommendation
    if "recommendation" in data and data["recommendation"] != previous_recommendation:
        _CAN_APPROVE(user)  # the Go/No-Go call stamps reviewed_by — it's an approval
    for field, val in data.items():
        setattr(study, field, val)
    if study.recommendation and study.recommendation != previous_recommendation:
        study.reviewed_by_id = user.id
        study.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(study)
    return _feasibility_response(db, study)
