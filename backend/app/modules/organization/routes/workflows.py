"""Organization › Approval Workflows (definitions) and the central approval
endpoints every module's UI uses (inbox, decide, cancel, status)."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.data_scope import scoped_models
from app.core.permission_registry import MODULES, is_admin_user
from app.core.permissions import require_feature_action, require_tab_action
from app.core.notification_events import notify_event
from app.core.events.security_alerts import WORKFLOW_CHANGE, alert_security
from app.db.session import get_db
from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.organization.models.approval import (
    APPROVER_FLAGS, APPROVER_RULES, CONDITION_OPS, ESCALATION_RULES, ApprovalWorkflow,
)
from app.modules.organization.services import approval_engine as engine

router = APIRouter(prefix="/organization/workflows", tags=["Organization - Workflows"])
approvals_router = APIRouter(prefix="/approvals", tags=["Approvals"])

_can_view = require_tab_action("organization", "workflows", "view")
_can_edit = require_tab_action("organization", "workflows", "edit")


class StagePayload(BaseModel):
    name: str
    approver_rule: str
    rule_config: dict = {}
    approval_mode: str = "any"
    conditions: list[dict] = []
    skip_if_no_approver: bool = False
    escalate_after_hours: int | None = None
    escalation_rule: str | None = None
    escalation_config: dict = {}


class WorkflowPayload(BaseModel):
    stages: list[StagePayload]
    is_active: bool | None = None
    allow_self_approval: bool | None = None
    distinct_approvers: bool | None = None
    require_permission: bool | None = None


class PreviewPayload(BaseModel):
    requester_id: int
    branch_id: int | None = None
    context: dict = {}
    # The workflow as edited on screen (not yet saved); omitted = the saved one.
    draft: WorkflowPayload | None = None


class DecisionPayload(BaseModel):
    decision: str
    comment: str | None = None
    # Why a document is returned, for the types that ask (the PO: po_mistake / pr_mistake). The choices come with each
    # request as return_reasons[].
    reason_code: str | None = None
    # Return only: "returner" (default) = after the fix it comes back to you only, earlier approvals stand; "all" = every stage again.
    resubmit_to: str | None = None


class CancelPayload(BaseModel):
    reason: str | None = None


class ReassignPayload(BaseModel):
    to_user_id: int
    reason: str = Field(max_length=500)


def _type_out(db: Session, tt: engine.TransactionType) -> dict:
    m = MODULES[tt.module_key]
    return {
        "key": tt.key, "module_key": tt.module_key, "module_label": m["label"], "subtab_key": tt.subtab_key,
        "subtab_label": m["subtabs"][tt.subtab_key], "label": tt.label, "description": tt.description,
        # Lists read from data (e.g. the requester's department) are filled in now.
        "context_fields": engine.resolved_context_fields(db, tt),
        "default_stages": [s.__dict__ for s in tt.default_stages],
    }


_FLAGS = {
    "is_active": "Approval required",
    "allow_self_approval": "Requester may approve own document",
    "distinct_approvers": "Different person per stage",
    "require_permission": "Approver also needs the Approve permission",
}


def _ensure_may_change_flags(db: Session, key: str, new: dict, actor: User) -> None:
    """Switching approval off, letting people approve their own document, or
    dropping the separate-person / permission rules removes a control, so only
    an admin may do it. A workflow editor still edits stages and keeps the
    flags as they are."""
    if is_admin_user(actor):
        return
    wf = engine.ensure_workflow(db, key)
    changed = [label for flag, label in _FLAGS.items() if new.get(flag) is not None and bool(new[flag]) != bool(getattr(wf, flag))]
    if changed:
        raise HTTPException(
            status_code=403,
            detail=f"Only an admin can change {', '.join(f'“{c}”' for c in changed)} — these switches remove approval controls. "
                   "Leave them as they are and save the stages, or ask an admin to change them.",
        )


def _tell_changed(db: Session, background_tasks: BackgroundTasks, key: str, actor: User, what: str) -> None:
    """organization.workflow_changed (core/events/organization.py)."""
    tt = engine.get_type(key)
    label = f"{MODULES[tt.module_key]['label']} › {tt.label}"
    notify_event(db, background_tasks, "organization", "workflow_changed", title=f"Approval workflow changed: {label}",
                 message=f"{actor.name or actor.email} {what} the approval workflow for {label}. "
                         "It applies to documents submitted from now on.", actor=actor)


@router.get("/meta")
async def workflow_meta(db: Session = Depends(get_db), _user: User = Depends(_can_view)):
    perms = sorted(f"{mk}:{tk}:{a}" for mk, m in MODULES.items() for tk, acts in m["actions"].items()
                   for a in acts if a in ("approve", "reject"))
    # The same permissions in words, for the pickers: grouped by module (in
    # module order), each "Tab — Approve" / "Section › Tab — Reject".
    options = [
        {"value": f"{mk}:{tk}:{a}", "module_key": mk, "module": m["label"],
         "label": f"{(m['groups'].get(tk) + ' › ') if m['groups'].get(tk) else ''}{m['subtabs'][tk]} — {a.capitalize()}"}
        for mk, m in MODULES.items() for tk, acts in m["actions"].items() for a in acts if a in ("approve", "reject")
    ]
    return {
        "approver_rules": APPROVER_RULES, "approver_flags": APPROVER_FLAGS, "escalation_rules": ESCALATION_RULES,
        "condition_ops": CONDITION_OPS, "approval_permissions": perms, "approval_permission_options": options,
        "roles": [{"id": r.id, "name": r.name} for r in db.query(Role).filter(Role.is_active.is_(True)).order_by(Role.name)],
    }


@router.get("")
async def list_workflows(db: Session = Depends(get_db), _user: User = Depends(_can_view)):
    stored = {w.key: w for w in db.query(ApprovalWorkflow).all()}
    out = []
    for key, tt in sorted(engine.transaction_types().items(), key=lambda kv: (MODULES[kv[1].module_key]["label"], kv[1].label)):
        wf = stored.get(key)
        stages = wf.stages if wf else None
        out.append({
            **_type_out(db, tt),
            "is_active": wf.is_active if wf else engine.WORKFLOWS_ON_BY_DEFAULT,
            # A row also exists for a type that was only opened or submitted once
            # (created from the defaults); it is customised only once someone saved it.
            "customised": wf is not None and wf.updated_by_id is not None,
            "stage_names": [s.name for s in stages] if stages is not None else [s.name for s in tt.default_stages],
            "updated_at": wf.updated_at if wf else None,
        })
    return out


@router.get("/{key}")
async def get_workflow(key: str, db: Session = Depends(get_db), _user: User = Depends(_can_view)):
    tt = engine.get_type(key)
    wf = engine.ensure_workflow(db, key)
    db.commit()
    return {"type": _type_out(db, tt), "workflow": engine.workflow_out(wf)}


def _workflow_problems(before: dict, after: dict) -> list[str]:
    """What a save did to weaken the workflow: stages removed, switched off, self-approval on, safeguards
    (distinct approvers, permission check) off, and per stage a changed approver rule / people, changed
    conditions (a stage can be skipped), 'skip if nobody' on, a changed approval mode or escalation.
    Stage names only - no values."""
    problems = []
    gone = [st["name"] for st in before["stages"] if st["name"] not in {x["name"] for x in after["stages"]}]
    if len(after["stages"]) < len(before["stages"]) or gone:
        problems.append(f"stages removed ({len(before['stages'])} before, {len(after['stages'])} now"
                        + (f"; removed: {', '.join(gone)}" if gone else "") + ")")
    if before["is_active"] and not after["is_active"]:
        problems.append("approval switched OFF (documents of this type no longer need approval)")
    if after["allow_self_approval"] and not before["allow_self_approval"]:
        problems.append("people may now approve their own documents")
    if before.get("distinct_approvers") and not after.get("distinct_approvers"):
        problems.append("the same person may now approve more than one stage")
    if before.get("require_permission") and not after.get("require_permission"):
        problems.append("approvers no longer need the Approve permission")
    old_by_name = {st["name"]: st for st in before["stages"]}
    for st in after["stages"]:
        old = old_by_name.get(st["name"])
        if old is None:
            continue
        what = []
        if old["approver_rule"] != st["approver_rule"] or (old["rule_config"] or {}) != (st["rule_config"] or {}):
            what.append("approver changed")
        if (old["conditions"] or []) != (st["conditions"] or []):
            what.append("conditions changed (the stage may be skipped)")
        if st["skip_if_no_approver"] and not old["skip_if_no_approver"]:
            what.append("now skipped when nobody can approve")
        if old["approval_mode"] != st["approval_mode"]:
            what.append("approval mode changed")
        if (old["escalate_after_hours"], old["escalation_rule"], old["escalation_config"] or {}) != (
                st["escalate_after_hours"], st["escalation_rule"], st["escalation_config"] or {}):
            what.append("escalation changed")
        if what:
            problems.append(f"stage '{st['name']}': {', '.join(what)}")
    return problems


def _alert_workflow_weakened(db: Session, actor: User, before: dict, after: dict) -> None:
    """Alert the admin and Partners when a save weakens or re-points the workflow (see _workflow_problems).
    A save that only adds stages is not alerted (the audit log still has it)."""
    problems = _workflow_problems(before, after)
    if not problems:
        return
    alert_security(db, WORKFLOW_CHANGE, f"Approval workflow '{after['name']}' weakened",
                   f"{actor.name} saved the approval workflow '{after['name']}': {'; '.join(problems)}.",
                   link=f"/dashboard/organization/workflows/{after['key']}", actor=actor)


@router.put("/{key}")
async def save_workflow(key: str, payload: WorkflowPayload, background_tasks: BackgroundTasks, db: Session = Depends(get_db),
                        actor: User = Depends(_can_edit)):
    if not payload.stages and payload.is_active is not False:
        raise HTTPException(status_code=422, detail="Add at least one stage — or switch the workflow off if this "
                                                    "transaction should not need approval.")
    data = payload.model_dump()
    _ensure_may_change_flags(db, key, data, actor)
    # The same check the editor shows, run again here so a workflow with a real
    # mistake (nobody could submit, a stage nobody can pass, the editor naming
    # themselves) is refused even if the page's check was stale or unavailable.
    blocking = [i["message"] for i in engine.check_workflow(db, key, data, actor)["issues"] if i.get("blocking")]
    if blocking:
        raise HTTPException(status_code=422, detail="Not saved — " + " ".join(blocking))
    before = engine.workflow_out(engine.ensure_workflow(db, key))
    wf = engine.save_workflow(db, key, data, actor)
    _tell_changed(db, background_tasks, key, actor, "saved with new settings" if wf.is_active else "switched off (no approval needed)")
    db.commit()
    _alert_workflow_weakened(db, actor, before, engine.workflow_out(wf))
    return {"type": _type_out(db, engine.get_type(key)), "workflow": engine.workflow_out(wf)}


@router.post("/{key}/reset")
async def reset_workflow(key: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db),
                         actor: User = Depends(require_feature_action("organization", "workflows", "reset", "edit"))):
    tt = engine.get_type(key)
    _ensure_may_change_flags(db, key, {"is_active": engine.WORKFLOWS_ON_BY_DEFAULT, "allow_self_approval": tt.allow_self_approval,
                                       "distinct_approvers": tt.distinct_approvers,
                                       "require_permission": tt.require_permission}, actor)
    # Restoring the built-in stages must not be a way round the save-time check:
    # refuse when a default stage would make this (non-admin) editor an approver.
    hits = engine.newly_approver_via_rule(db, key, {"stages": tt.default_stages}, actor)
    if hits:
        raise HTTPException(status_code=422, detail="Not reset — " + " ".join(engine.self_approver_rule_message(i) for i in hits))
    before = engine.workflow_out(engine.ensure_workflow(db, key))
    wf = engine.reset_workflow(db, key, actor)
    _tell_changed(db, background_tasks, key, actor, "reset to the module default")
    db.commit()
    after = engine.workflow_out(wf)
    alert_security(db, WORKFLOW_CHANGE, f"Approval workflow '{wf.name}' reset",
                   f"{actor.name} reset the approval workflow '{wf.name}' to the module default "
                   f"({len(before['stages'])} stage(s) before, {len(after['stages'])} now"
                   f"{'; approval is now OFF' if before['is_active'] and not after['is_active'] else ''}).",
                   link=f"/dashboard/organization/workflows/{key}", actor=actor)
    return {"type": _type_out(db, engine.get_type(key)), "workflow": engine.workflow_out(wf)}


@router.post("/{key}/preview")
async def preview_workflow(key: str, payload: PreviewPayload, db: Session = Depends(get_db),
                           _user: User = Depends(require_feature_action("organization", "workflows", "simulate", "view"))):
    requester = db.get(User, payload.requester_id)
    if not requester:
        raise HTTPException(status_code=404, detail="Pick an existing user to preview as the requester.")
    stages = engine.preview(db, key, requester=requester, context=payload.context, branch_id=payload.branch_id,
                            draft=payload.draft.model_dump() if payload.draft else None)
    db.rollback()
    return {"stages": stages}


@router.post("/{key}/check")
async def check_workflow(key: str, payload: WorkflowPayload, db: Session = Depends(get_db),
                         user: User = Depends(require_feature_action("organization", "workflows", "simulate", "view"))):
    """Dry-run the workflow as edited (not yet saved) against everyone who can
    raise this document: who would be refused, and weak controls."""
    out = engine.check_workflow(db, key, payload.model_dump(), user)
    db.rollback()
    return out


@router.get("/{key}/history")
async def workflow_history(key: str, db: Session = Depends(get_db),
                           _user: User = Depends(require_feature_action("organization", "workflows", "history", "view"))):
    out = engine.workflow_history(db, key)
    db.commit()
    return out


@router.get("/-/approves-in/role/{role_id}")
async def approves_in_role(role_id: int, db: Session = Depends(get_db),
                           _user: User = Depends(require_tab_action("organization", "roles", "view"))):
    """Read-only: the workflow stages this role's holders approve in."""
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="This role no longer exists — go back to the role list and reload.")
    return engine.approves_in_role(db, role)


@router.get("/-/approves-in/user/{user_id}")
async def approves_in_user(user_id: int, db: Session = Depends(get_db),
                           _user: User = Depends(require_tab_action("organization", "users", "view"))):
    """Read-only: the workflow stages this person can approve in, and the
    approvals waiting on them now."""
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="This user no longer exists — go back to the user list and reload.")
    return engine.approves_in_user(db, target)


@router.get("/-/data-scope-models")
async def data_scope_models(_user: User = Depends(_can_view)):
    """Which record tables each module scopes (for the admin's reference)."""
    out: dict[str, list[str]] = {}
    for spec in scoped_models().values():
        out.setdefault(spec.module_key, []).append(spec.label)
    return out


# ── Central approval endpoints (any signed-in user) ──────────────────────

@approvals_router.get("/types")
async def approval_types(_user: User = Depends(get_current_user)):
    """Document types that go through approval (labels only) — for delegation pickers."""
    return [
        {"key": tt.key, "module_key": tt.module_key, "module_label": MODULES[tt.module_key]["label"], "label": tt.label,
         "subtab_key": tt.subtab_key, "subtab_label": MODULES[tt.module_key]["subtabs"][tt.subtab_key], "description": tt.description,
         "context_fields": {}, "default_stages": []}
        for tt in sorted(engine.transaction_types().values(), key=lambda t: (MODULES[t.module_key]["label"], t.label))
    ]


@approvals_router.get("/inbox")
async def approval_inbox(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return engine.inbox(db, user)


@approvals_router.get("/mine")
async def my_approval_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return engine.my_requests(db, user)


@approvals_router.get("/returned")
async def returned_to_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """My requests returned for changes and not yet submitted again (dashboard › Needs your action)."""
    return engine.returned_to_me(db, user)


@approvals_router.get("/decided")
async def decided_by_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return engine.decided_by_me(db, user)


def _ensure_can_see_entity_approvals(db: Session, user: User, entity_type: str, entity_id: int) -> None:
    """Approval history carries the document's title, amount and approver
    comments, so it is shown only to the approval's own parties (requester,
    approvers, deciders, delegates / escalation targets) and to people who can
    open the record itself: a view grant in its module (self-service tabs such
    as My HR excluded) AND the record inside their data scope."""
    from app.core.data_scope import ensure_in_scope
    from app.core.permission_registry import can_view_tab, is_admin_user
    from app.modules.organization.models.approval import ApprovalRequest

    if is_admin_user(user):
        return
    reqs = db.query(ApprovalRequest).filter(
        ApprovalRequest.entity_type == entity_type, ApprovalRequest.entity_id == entity_id).all()
    if not reqs:
        return  # nothing to disclose
    for req in reqs:
        if req.requester_id == user.id:
            return
        for s in req.steps:
            if user.id in (s.approver_id, s.decided_by_id) or user.id in (s.escalated_to_ids or []):
                return
    if engine.can_act_on_entity(db, user, entity_type, entity_id):
        return
    module_key = reqs[0].module_key
    subtabs = (MODULES.get(module_key) or {}).get("subtabs") or {}
    if any(can_view_tab(user, module_key, t) for t in subtabs if t != "me"):
        spec = next((sp for sp in scoped_models().values() if sp.entity_type == entity_type), None)
        record = db.get(spec.model, entity_id) if spec else None
        if record is not None:
            ensure_in_scope(db, user, record)
        return
    label = (MODULES.get(module_key) or {}).get("label", module_key)
    raise HTTPException(
        status_code=403,
        detail=f"You can't see the approval history of this document: you are not its "
               f"requester or one of its approvers, and you have no view access to the {label} module. Ask an admin to "
               "grant view on the relevant tab in Organization › Role & Permissions if you need it.",
    )


@approvals_router.get("/entity/{entity_type}/{entity_id}")
async def entity_approval_status(entity_type: str, entity_id: int, db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    _ensure_can_see_entity_approvals(db, user, entity_type, entity_id)
    return engine.entity_status(db, entity_type, entity_id, user)


@approvals_router.post("/requests/{request_id}/decide")
async def decide_request(request_id: int, payload: DecisionPayload, db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    req = engine.decide(db, request_id, user, payload.decision, payload.comment, reason_code=payload.reason_code,
                        resubmit_to=payload.resubmit_to)
    db.commit()
    return engine.request_out(db, req, user)


@approvals_router.post("/requests/{request_id}/steps/{step_id}/reassign")
async def reassign_request_step(request_id: int, step_id: int, payload: ReassignPayload, db: Session = Depends(get_db),
                                user: User = Depends(get_current_user)):
    """Admin hands one open approval step to another person; the admin never decides it."""
    req = engine.reassign_step(db, request_id, step_id, payload.to_user_id, user, payload.reason)
    db.commit()
    return engine.request_out(db, req, user)


@approvals_router.post("/requests/{request_id}/cancel")
async def cancel_request(request_id: int, payload: CancelPayload, db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    req = engine.cancel(db, request_id, user, payload.reason)
    db.commit()
    return engine.request_out(db, req, user)
