"""Procurement approvals on the central approval engine
(Organization › Approval Workflows — app/modules/organization/services/approval_engine.py).

Two transaction types:

    p2p.purchase_requisition   entity p2p_request        (P2PRequest.id)       tab purchase_requisitions
    p2p.purchase_order         entity p2p_purchase_order (P2PPurchaseOrder.id) tab purchase_orders

Default routing = the Procurement › Settings scheme that was in force before
the move (2026-10-07):

    PR: every Settings "PR approver" approves (all must).
    PO: every Settings "PO approver (level 1)" approves (all must), then ANY ONE
        Partner (Organization › Company Info › Partners) gives the final approval;
        someone who approved at level 1 can't also be that Partner.

The stored workflows are created from the values those settings still hold —
by `migrate_p2p_approval_workflows` at deploy, or lazily on the first
submission (`seed_workflows`) — so nothing changes for users on cut-over day.
From then on the admin edits the stages in Organization › Approval Workflows;
the static StageDefs registered below are only what "Reset to default" gives.

Approvers decide through the central /approvals endpoints (ApprovalPanel) or
the module's compatibility endpoints (/p2p/requests/{id}/approve, /approve-po,
/reject), which just call engine.decide.

Every submission goes through the engine and marks the requisition
approval_scheme = "engine". The old pre-workflow approval code is gone
(2026-11-06): a requisition or PO that was still waiting on it (no engine
request) is moved into the engine the first time someone tries to approve or
reject it (routes/p2p_requests.py), and the tables p2p_request_approvals /
p2p_request_po_approvers stay readable as history.

What the admin's stage conditions can test:
    PR: Estimated value (amount: lines x Item Master price), Some lines have no price,
        project type / purpose / category / priority / requirement type, Requester's department.
    PO: the PO value (amount), Quantity above requisition, Vendor is not the lowest quote (L1)
        on a line, Single / limited quotation, vendor, plus the requisition's fields above.
"""
from __future__ import annotations

import asyncio
import logging
import threading
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.priority import PRIORITIES, PRIORITY_LABELS
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep, ApprovalWorkflow
from app.modules.organization.services import approval_engine as engine
from app.modules.organization.services.approval_engine import StageDef, TransactionType, register_transaction
from app.modules.p2p.models.p2p_request import (
    ENGINE_SCHEME, LINE_CATEGORY, P2P_CATEGORIES, P2P_PROJECT_TYPES, P2P_PURPOSES, P2P_REQUIREMENT_TYPES, P2PRequest,
)
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_ref import po_label, po_phrase, tally_no
from app.modules.p2p.po_split import live_pos

logger = logging.getLogger(__name__)

PR_KEY = "p2p.purchase_requisition"
PO_KEY = "p2p.purchase_order"
PR_ENTITY = "p2p_request"
PO_ENTITY = "p2p_purchase_order"

# Why an approver returns a PO (owner, 2026-12-02). Picked in the Return dialog; the engine refuses a return without one.
# PO mistake: the Tally PO itself is wrong -> Accounts upload a corrected one, then the buyer re-checks the terms pages.
# PR mistake: the requisition side is wrong -> no re-upload; the buyer fixes / adjusts and sends the same Tally PO again.
PO_RETURN_REASONS: dict[str, tuple[str, str]] = {
    "po_mistake": (
        "PO mistake - Accounts upload a corrected Tally PO",
        "The Tally PO itself is wrong (price, quantity, vendor or PO number). It goes back to Accounts to upload a corrected "
        "Tally PO, then to the purchaser to check the terms pages, and approval starts again."),
    "pr_mistake": (
        "PR mistake - the purchaser fixes and resubmits, same Tally PO",
        "The requisition side is wrong (for example the Project Head). The Tally PO stays as it is; once the requisition is fixed "
        "the purchaser may adjust the terms pages and sends the PO for approval again."),
}


# ── Background work from inside on_decided ───────────────────────────────

class _AfterDecisionTasks:
    """Stand-in for FastAPI BackgroundTasks inside on_decided: the decision may
    arrive through the central /approvals endpoint, which has no
    BackgroundTasks for this module, so the notification rule's emails are sent
    from a short-lived thread instead (fire_rule only adds the task)."""

    def add_task(self, fn, *args, **kwargs) -> None:
        def _run() -> None:
            try:
                result = fn(*args, **kwargs)
                if asyncio.iscoroutine(result):
                    asyncio.run(result)
            except Exception:  # an email must never break an approval
                logger.exception("Procurement notification email failed")

        threading.Thread(target=_run, daemon=True).start()


def _fire(db: Session, event: str, title: str, message: str, pr: P2PRequest, actor: User) -> None:
    from app.core.notify_rules import fire_rule
    from app.modules.p2p.routes.p2p_requests import _pr_details

    fire_rule(db, _AfterDecisionTasks(), "p2p", event, title, message, PR_ENTITY, pr.id, actor, _pr_details(pr, actor))


# ── Context the admin's stage conditions can test ────────────────────────

_COMMON_CONTEXT_FIELDS = {
    "project_type": {"label": "Project type", "type": "choice", "choices": list(P2P_PROJECT_TYPES),
                     "choice_labels": {"existing": "Existing project", "new": "New project"}},
    "purpose": {"label": "Purpose", "type": "choice", "choices": list(P2P_PURPOSES), "choice_labels": dict(P2P_PURPOSES)},
    "category_code": {"label": "Category", "type": "choice", "choices": [c for c in P2P_CATEGORIES if c != LINE_CATEGORY],
                      "choice_labels": {k: f"{v} ({k})" for k, v in P2P_CATEGORIES.items()}},
    # The project manager of the project a production requisition is
    # for (picked on the project) — a "Person named on the record" stage with
    # an "Applies when: Purpose = Production" condition.
    "project_manager_id": {"label": "Project manager (of the project)", "type": "user",
                           "missing": "Project {ref} has no project manager — pick one on the project "
                                      "(Project Management › All Projects), then submit again.",
                           "missing_ref": "order_project_ref"},
    "priority": {"label": "Priority", "type": "choice", "choices": list(PRIORITIES),
                 "choice_labels": dict(PRIORITY_LABELS)},
    "requirement_type": {"label": "Requirement type", "type": "choice", "choices": list(P2P_REQUIREMENT_TYPES),
                         "choice_labels": {t: t for t in P2P_REQUIREMENT_TYPES}},
    # A pick-list of the Departments in Organization › Department (the value is the department id;
    # approval_engine.register_choice_source("departments")). The requester's department NAME is still
    # kept in the context as "department" so a stage saved before this change keeps evaluating, but it
    # is no longer offered to admins.
    "department_id": {"label": "Requester's department", "type": "choice", "choices_from": "departments"},
}
_PR_CONTEXT_FIELDS = {
    **_COMMON_CONTEXT_FIELDS,
    # Requisitions carry no prices: the value is the estimate below (quantity x the best known rate).
    "amount": {"label": "Estimated value (₹, from Item Master prices)", "type": "number"},
    "has_unpriced_lines": {"label": "Some lines have no price in Item Master", "type": "bool"},
    # Picked on the PR form for a project requisition (2026-11-18) - the "Project head" stage.
    "project_head_id": {"label": "Project head (picked on the requisition)", "type": "user",
                        "missing": "No Project Head is picked on this requisition - edit it, pick the Project Head, then submit again."},
}
_PO_CONTEXT_FIELDS = {
    **_COMMON_CONTEXT_FIELDS,
    "vendor_name": {"label": "Vendor", "type": "text"},
    "qty_above_requisition": {"label": "Quantity above requisition", "type": "bool"},
    "non_l1_award": {"label": "Vendor is not the lowest quote (L1) on a line", "type": "bool"},
    "single_quotation": {"label": "Single / limited quotation", "type": "bool"},
    # Accounts PO (2026-11-26): the Tally PO's rate differs from the rate awarded to the vendor on the RFQ.
    "rate_differs_from_award": {"label": "Rate differs from the award (Accounts upload)", "type": "bool"},
    # The Project Head picked on the PO's requisition (2026-11-19): a PO stage can go to the same person.
    "project_head_id": {"label": "Project head (picked on the requisition)", "type": "user",
                        "missing": "No Project Head is picked on this PO's requisition - edit the requisition, pick the Project Head, then submit the PO again."},
}


def _condition_category(pr: P2PRequest) -> str | None:
    """The category approval conditions see. A requisition from the PR form has
    no category of its own (LINE_CATEGORY, 2026-10-27): it is judged by its
    purpose's usual category (Procurement › Settings › Purpose rules), so a
    stage such as "Category = Capital Equipment" still applies to it."""
    if pr.category_code != LINE_CATEGORY:
        return pr.category_code
    from sqlalchemy.orm import object_session

    from app.modules.p2p.purpose import resolve_purpose_rules
    rules = resolve_purpose_rules(object_session(pr)).get(pr.purpose or "")
    return (rules or {}).get("category") or pr.category_code


def _requester_department_id(db: Session, pr: P2PRequest) -> int | None:
    """The requester's Department (by id, else by name at their plant) — what the
    'Requester's department' condition compares with. None when they have none."""
    from app.modules.organization.services.department_membership import user_department

    requester = db.get(User, pr.requested_by_id) if pr.requested_by_id else None
    dept = user_department(db, requester)
    return dept.id if dept is not None else None


def _pr_context(pr: P2PRequest) -> dict:
    from sqlalchemy.orm import object_session

    db = object_session(pr)
    ctx = {
        "project_type": pr.project_type, "purpose": pr.purpose, "category_code": _condition_category(pr), "priority": pr.priority,
        "requirement_type": pr.requirement_type, "department": pr.department, "project_manager_id": None,
        "department_id": _requester_department_id(db, pr) if db is not None else None,
        "project_head_id": pr.project_head_id,
    }
    if pr.order_project_id:
        from app.modules.projects.models.project import PmProject
        op = db.get(PmProject, pr.order_project_id)
        if op is not None:
            ctx["project_manager_id"] = op.project_manager_id
            ctx["order_project_ref"] = op.project_code
    return ctx


# ── Decision handlers ────────────────────────────────────────────────────

def _deciding_step(req: ApprovalRequest) -> ApprovalRequestStep | None:
    """The step decided last (the one that finished the request)."""
    def _at(s: ApprovalRequestStep) -> datetime:
        # Rows read back from the DB may be naive; the one just decided is aware.
        return s.decided_at if s.decided_at.tzinfo else s.decided_at.replace(tzinfo=timezone.utc)

    decided = [s for s in req.steps if s.decided_at is not None]
    return max(decided, key=lambda s: (_at(s), s.id or 0)) if decided else None


def _purchase_approver_becomes_buyer(db: Session, pr: P2PRequest, actor: User) -> None:
    """Owner, 2026-11-30: the Purchase team member who gives a requisition its final approval becomes its buyer
    when it has none yet - the person who accepted it into Procurement works it. Purchase team = Purchase Desk
    holders (the workflow's "Purchase team" stage). Never replaces a buyer already set, never makes the requester
    the buyer of their own requisition, and an admin or Partner signing last does not become the buyer. The lines
    with no buyer of their own follow it in _route_lines_on_approval; "Move to another buyer" still re-assigns."""
    from app.modules.p2p.routes.p2p_requests import _write_audit, _works_every_pr

    from app.core.permission_registry import is_admin_user

    if (pr.assigned_buyer_id is not None or actor.id == pr.requested_by_id or is_admin_user(actor)
            or not _works_every_pr(actor)):
        return
    pr.assigned_buyer_id = actor.id
    pr.assignment_date = datetime.now(timezone.utc).date()
    who = actor.name or actor.email
    _write_audit(db, pr.id, "buyer_assigned", actor,
                 summary=f"{who} approved {pr.p2p_number} for the Purchase team and became its purchaser.")


def _pr_decided(db: Session, req: ApprovalRequest, outcome: str, actor: User) -> None:
    from app.modules.p2p.routes.p2p_requests import _route_lines_on_approval, _write_audit

    pr = db.get(P2PRequest, req.entity_id)
    if pr is None or pr.status != "submitted":
        return  # e.g. the requisition itself is being cancelled — its route sets the status
    who = actor.name or actor.email
    step = _deciding_step(req)
    comment = step.comment if step else None
    if outcome == "approved":
        pr.status = "approved"
        pr.approved_by_id = actor.id
        pr.approved_at = datetime.now(timezone.utc)
        _write_audit(db, pr.id, "approved", actor, summary=f"{pr.p2p_number} got its final approval ({who}).",
                     old_status="submitted", new_status="approved")
        _purchase_approver_becomes_buyer(db, pr, actor)
        # Stock may have moved since creation — re-check and auto-route the
        # lines (out of stock → procurement; in stock → buyer issues it).
        _route_lines_on_approval(db, pr, actor)
        _fire(db, "pr_approved", "Purchase Requisition Approved",
              f"PR '{pr.p2p_number}' got its final approval from {who}.", pr, actor)
    elif outcome == "rejected":
        pr.status = "rejected"
        pr.rejected_reason = comment
        pr.rejected_by_role = (step.stage_name if step else "approver")[:30]
        pr.rejected_by_name = who
        note = f" Reason: {comment}" if comment else ""
        _write_audit(db, pr.id, "rejected", actor, summary=f"{who} rejected P2P request {pr.p2p_number}.{note}",
                     old_status="submitted", new_status="rejected")
        _fire(db, "pr_rejected", "Purchase Requisition Rejected", f"PR '{pr.p2p_number}' was rejected by {who}.{note}", pr, actor)
    else:  # returned for changes, or the requester withdrew it
        pr.status = "returned"
        what = "returned it for changes" if outcome == "returned" else "withdrew it from approval"
        note = f" Comment: {comment}" if outcome == "returned" and comment else ""
        _write_audit(db, pr.id, "returned", actor, summary=f"{who} {what} ({pr.p2p_number}).{note}",
                     old_status="submitted", new_status="returned")
    from app.modules.p2p import notify as p2p_notify
    p2p_notify.pr_decided(db, _AfterDecisionTasks(), pr, actor, outcome, comment)


def _po_decided(db: Session, req: ApprovalRequest, outcome: str, actor: User) -> None:
    """A PO's own approval request finished. Each PO has its own approval and a
    decision changes ONLY that PO (multi-buyer split, 2026-10-31): a rejection
    cancels just that PO and frees its quantity, a return puts just that PO back
    to draft, an approval releases just that PO. The requisition is never
    rejected or returned by a PO decision; its header status is rolled up from
    all its POs afterwards."""
    po = db.get(P2PPurchaseOrder, req.entity_id)
    pr = db.get(P2PRequest, po.p2p_request_id) if po is not None and po.p2p_request_id else None
    if po is None or pr is None:
        return
    if po.status != "issued":
        return  # e.g. the PO itself is being cancelled or withdrawn — its route sets the status
    _split_po_decided(db, req, outcome, actor, pr, po)


def _split_po_decided(db: Session, req: ApprovalRequest, outcome: str, actor: User, pr: P2PRequest, po: P2PPurchaseOrder) -> None:
    """One PO decided: only that PO changes (a rejection cancels just it and
    frees its PR quantity for another PO; the award stays so the buyer can
    re-upload); the requisition's status is then rolled up from all its POs."""
    from app.modules.p2p import po_split
    from app.modules.p2p.info_records import upsert_from_po
    from app.modules.p2p.routes.p2p_requests import _write_audit

    who = actor.name or actor.email
    step = _deciding_step(req)
    comment = step.comment if step else None
    note = f" Comment: {comment}" if comment else ""
    if outcome == "approved":
        upsert_from_po(db, po)
        pr.po_approved_at = datetime.now(timezone.utc)
        pr.po_approved_by_id = actor.id
        pr.po_approved_by_name = who
        pr.po_approved_role = step.stage_name[:30] if step else None
        pr.po_approval_comment = comment
        _write_audit(db, pr.id, "po_fully_approved", actor, summary=f"{po_phrase(po)} for {pr.p2p_number} got its final approval ({who}).")
        _fire(db, "po_approved", "Purchase Order Approved",
              f"The {po_phrase(po)} for PR '{pr.p2p_number}' got its final approval from {who}.", pr, actor)
        # No "Move to GRN" any more (owner, 2026-12-09): an Accounts PO goes to the store with its final approval.
        from app.modules.p2p.po_desk import release_on_approval
        release_on_approval(db, po, pr, actor)
        # The purchaser's next step (owner, 2026-12-03): send the approved PO to the vendor.
        from app.modules.p2p import po_terms
        buyer_id = po_terms.po_buyer_id(db, po)
        if buyer_id:
            from app.utils.notifications import notify_user
            notify_user(db, buyer_id, f"{po_phrase(po)} approved - send it to the vendor",
                        f"{po_phrase(po)} to {po.vendor_name or 'the vendor'} ({pr.p2p_number}) got its final approval from {who}. "
                        "Open it and click Send to vendor - the PO goes with its terms pages from your mailbox. The store can "
                        "already receive the goods against it.",
                        "p2p_po_send_to_vendor", entity_type=PO_ENTITY, entity_id=po.id)
    elif outcome == "rejected":
        po.status = "cancelled"
        from app.modules.p2p.pre_po import reopen_receipt_for_cancelled_po
        reopen_receipt_for_cancelled_po(db, po, actor)
        _write_audit(db, pr.id, "po_cancelled", actor,
                     summary=f"{who} rejected {po_phrase(po)} of {pr.p2p_number}; it is cancelled and its lines can go on another PO.{note}",
                     old_status="issued", new_status="cancelled")
    else:
        po.status = "draft"
        what = "returned the PO for changes" if outcome == "returned" else "withdrew the PO from approval"
        reason = getattr(req, "return_reason", None) if outcome == "returned" else None
        why = f" [{engine.return_reason_label(engine.get_type(PO_KEY), reason)}]" if reason else ""
        _write_audit(db, pr.id, "po_returned", actor, summary=f"{who} {what} ({po_label(po)}, {pr.p2p_number}).{why}{note}")
        _route_accounts_po_back(db, pr, po, actor, reason)
    db.flush()
    po_split.rollup_pr_status(db, pr, actor.id, force=True)
    _after_po_decision_desk(db, po, outcome)
    from app.modules.p2p import notify as p2p_notify
    p2p_notify.po_decided(db, _AfterDecisionTasks(), pr, po, actor, outcome, comment, req.requester_id)
    if outcome != "approved":
        _tell_po_buyer_and_requester(db, pr, po, actor, outcome, comment,
                                     reason=getattr(req, "return_reason", None) if outcome == "returned" else None)


def _route_accounts_po_back(db: Session, pr: P2PRequest, po: P2PPurchaseOrder, actor: User, reason: str | None) -> None:
    """A PO Accounts uploaded came back (returned or withdrawn): where does it wait now?
    po_mistake -> Accounts upload a corrected Tally PO (waiting_on = accounts_reupload); a PR mistake, a withdrawal or a return
    with no reason -> the buyer, with the terms pages editable again (buyer_terms). The terms were submitted once: that is
    cleared, the buyer submits them again. A PO the buyer uploaded himself (older RFQs) keeps no waiting state - the reason is
    only recorded."""
    # Any PO: what was frozen at submission is no longer in force once the PO is back with its buyer (it is frozen again at the next submit).
    po.terms_submitted_at = None
    po.terms_submitted_by_id = None
    if not po.store_release_required:
        return
    po.waiting_on = "accounts_reupload" if reason == "po_mistake" else "buyer_terms"


def _desk_handoff_of(db: Session, po: P2PPurchaseOrder):
    from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff

    if not po.rfq_id or not po.vendor_quotation_id:
        return None
    return (db.query(RFQVendorHandoff)
            .filter(RFQVendorHandoff.rfq_id == po.rfq_id, RFQVendorHandoff.vendor_quotation_id == po.vendor_quotation_id,
                    RFQVendorHandoff.withdrawn_at.is_(None)).first())


def _after_po_decision_desk(db: Session, po: P2PPurchaseOrder, outcome: str) -> None:
    """Accounts flow (2026-11-26): move the RFQ's stage with the decision (an approved PO is already with the store,
    release_on_approval - no Move to GRN since 2026-12-09)."""
    from app.modules.p2p import rfq_handoff
    from app.modules.p2p.models.rfq import RFQ

    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    if rfq is not None:
        rfq_handoff.recompute(db, rfq)


def _tell_po_buyer_and_requester(db: Session, pr: P2PRequest, po: P2PPurchaseOrder, actor: User,
                                 outcome: str, comment: str | None, reason: str | None = None) -> None:
    """A PO rejected / returned / withdrawn: its buyer and the requester get a bell with the reason - the generic decision
    notice carries no reason and skips the requester. Bell only, never Teams, except the one assignment below.

    A PO Accounts uploaded (store_release_required): the buyer is the RFQ's buyer (never the Accounts uploader).
      * PO mistake: the Accounts users (and the uploader) get the assignment 'upload a corrected Tally PO'
        (p2p_po_desk_reupload); the buyer and the requester are told it is with Accounts.
      * PR mistake / withdrawn / no reason: it is back with the buyer, terms pages editable again.
    Any other PO (older RFQs, the buyer uploaded it): the buyer, the requester and whoever made it, as before."""
    from app.modules.p2p import po_terms, rfq_handoff
    from app.modules.p2p.models.rfq import RFQ
    from app.utils.notifications import notify_user

    accounts_po = bool(po.store_release_required)
    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    buyer_id = po_terms.po_buyer_id(db, po) if accounts_po else ((rfq.buyer_id if rfq else None) or po.created_by_id)
    who = actor.name or actor.email
    reason_label = engine.return_reason_label(engine.get_type(PO_KEY), reason)
    why = (f" Reason: {reason_label}." if reason_label else "") + (f" Comment: {comment}" if comment else "")
    if outcome == "rejected":
        what, nxt = "rejected", "It is cancelled; its quantity is back with the purchaser to upload a PO again or pick another vendor."
    elif outcome == "returned":
        what = "returned for changes"
        if not accounts_po:
            nxt = "It is back in draft with its purchaser."
        elif reason == "po_mistake":
            nxt = "The Tally PO itself is wrong: Accounts will upload a corrected Tally PO, then the purchaser checks the terms pages again and sends it for approval."
        else:
            nxt = ("It is back with the purchaser: the Tally PO stays, the terms pages can be changed again, and the purchaser sends it for approval "
                   "again from 'Add terms pages'.")
    else:  # withdrawn
        what = "withdrawn from approval"
        nxt = ("It is back with the purchaser: the terms pages can be changed again, and the purchaser sends it for approval again from 'Add terms pages'."
               if accounts_po else "It is back in draft with its purchaser.")
    asked = set()
    if accounts_po and outcome != "rejected" and reason == "po_mistake":
        handoff = _desk_handoff_of(db, po)
        asked = {*rfq_handoff.po_desk_user_ids(db), *({po.document_uploaded_by_id} if po.document_uploaded_by_id else set())} - {None, actor.id}
        for uid in asked:
            notify_user(db, uid, title=f"{po_phrase(po)} returned - upload a corrected Tally PO",
                        message=(f"{who} returned {po_phrase(po)} ({po.vendor_name or 'vendor'}) of {pr.p2p_number} as a PO mistake.{why} "
                                 "Correct it in Tally, then open Procurement > Purchase Orders, upload the corrected Tally PO (the PO number stays) "
                                 "and fix any line price or quantity first if needed."),
                        notification_type="p2p_po_desk_reupload",
                        entity_type="po_desk_handoff" if handoff is not None else PO_ENTITY,
                        entity_id=handoff.id if handoff is not None else po.id)
    # The buyer, the requester and whoever uploaded the PO (an Accounts PO's uploader only when it is rejected - a return goes to
    # the buyer, or to Accounts through the assignment above).
    people = {buyer_id, pr.requested_by_id} | (set() if accounts_po and outcome != "rejected" else {po.created_by_id})
    for uid in people - {None, actor.id} - asked:
        notify_user(db, uid, title=f"{po_phrase(po)} {what}",
                    message=f"{who} {what} {po_phrase(po)} on {pr.p2p_number}.{why} {nxt}",
                    notification_type="p2p_po_" + ("rejected" if outcome == "rejected" else "returned"),
                    entity_type="p2p_request", entity_id=pr.id)


register_transaction(TransactionType(
    key=PR_KEY, module_key="p2p", subtab_key="purchase_requisitions", label="Purchase requisition",
    entity_type=PR_ENTITY, url="/dashboard/p2p/{id}?from=approval",
    description="A purchase requisition raised in Procurement (or imported). Until 2026-10-08 the approvers were "
                "the 'PR approvers' in Procurement › Settings, every one of whom had to approve.",
    context_fields=_PR_CONTEXT_FIELDS,
    # Only what "Reset to default" gives once the old Settings list is gone —
    # the live workflow is seeded from Settings (seed_workflows).
    default_stages=[StageDef("PR approvers", "permission", {"permission": "p2p:purchase_requisitions:approve"})],
    # Named approvers approve with 'View' only (RBAC 2026-10-08). Four-eyes by default (owner 2026-12-07):
    # nobody approves their own requisition, so "Reset to default" never turns self-approval back on.
    require_permission=False, allow_self_approval=False, distinct_approvers=False,
    # Approver's comment is mandatory (2026-09-30) — it goes on the approval trail.
    comment_required_on_approve=True,
    on_decided=_pr_decided,
    still_returned=lambda db, pr_id: (db.query(P2PRequest.status).filter(P2PRequest.id == pr_id).scalar() == "returned"),
))

register_transaction(TransactionType(
    key=PO_KEY, module_key="p2p", subtab_key="purchase_orders", label="Purchase order",
    entity_type=PO_ENTITY, url="/dashboard/p2p/purchase-orders/{id}",
    description="A purchase order sent for approval (RFQ › PO draft › Submit). Until 2026-10-08: every Settings "
                "'PO approver (level 1)', then any one Director.",
    context_fields=_PO_CONTEXT_FIELDS,
    default_stages=[StageDef("Director (final approval)", "partner")],
    # One person can't fill both levels, and the buyer who sends the PO can't
    # approve it themselves (segregation of duties).
    require_permission=False, allow_self_approval=False, distinct_approvers=True,
    # Approver's comment is mandatory (2026-09-30) — it goes on the approval trail.
    comment_required_on_approve=True,
    # A returned PO says WHY (2026-12-02): PO mistake -> Accounts re-upload; PR mistake -> the buyer fixes and resubmits.
    return_reasons=PO_RETURN_REASONS,
    on_decided=_po_decided,
    still_returned=lambda db, po_id: (db.query(P2PPurchaseOrder.status).filter(P2PPurchaseOrder.id == po_id).scalar() == "draft"),
))


# ── Seeding the workflows from the old Procurement › Settings ────────────

def _legacy_setting_user_ids(db: Session, key: str) -> list[int]:
    """Active user ids still stored under a removed Procurement setting
    (pr_approvers / po_approvers), read straight from module_settings."""
    from app.modules.main.models.module_setting import ModuleSetting

    row = (
        db.query(ModuleSetting)
        .filter(ModuleSetting.module_key == "p2p", ModuleSetting.key == key, ModuleSetting.branch_id.is_(None))
        .first()
    )
    ids = [i for i in (row.value if row is not None and isinstance(row.value, list) else []) if isinstance(i, int)]
    if not ids:
        return []
    active = {u.id for u in db.query(User.id).filter(User.id.in_(ids), User.is_active.is_(True)).all()}
    return [i for i in dict.fromkeys(ids) if i in active]


def _stages_from_settings(db: Session, key: str) -> list[StageDef] | None:
    if key == PR_KEY:
        ids = _legacy_setting_user_ids(db, "pr_approvers")
        return [StageDef("PR approvers", "specific_users", {"user_ids": ids}, approval_mode="all")] if ids else None
    ids = _legacy_setting_user_ids(db, "po_approvers")
    level1 = [StageDef("PO approvers", "specific_users", {"user_ids": ids}, approval_mode="all")] if ids else []
    return level1 + [StageDef("Director (final approval)", "partner")]


def seed_workflows(db: Session) -> None:
    """Create the stored Procurement workflows from the old Settings approver
    lists if they don't exist yet. Flushes, never commits."""
    for key in (PR_KEY, PO_KEY):
        if db.query(ApprovalWorkflow.id).filter(ApprovalWorkflow.key == key).first() is not None:
            continue
        tt = engine.get_type(key)
        stages = _stages_from_settings(db, key)
        static = tt.default_stages
        if stages:
            tt.default_stages = stages
        try:
            engine.ensure_workflow(db, key)
        finally:
            tt.default_stages = static


def migrate_p2p_approval_workflows(bind) -> None:
    """Data migration for the combined central-authorization migration: turn
    Procurement › Settings pr_approvers / po_approvers into the stored
    approval workflows p2p.purchase_requisition / p2p.purchase_order (only if
    an admin hasn't created them already). Safe to run more than once."""
    from sqlalchemy.orm import Session as _Session

    session = _Session(bind=bind)
    try:
        seed_workflows(session)
        session.commit()
    finally:
        session.close()


# ── What the approver is told about value and risk ───────────────────────

def _unit_estimate(db: Session, store_item_id: int | None, cache: dict) -> float:
    """Best known unit rate of an Item Master item, 0 when none: the rate of the last
    approved PO for it, else its moving average cost, else its standard cost."""
    if not store_item_id:
        return 0.0
    if store_item_id not in cache:
        from app.modules.p2p.info_records import price_history
        from app.modules.store.models.item import StoreItem

        # price_history keeps released POs only, after reading a window of the newest lines — a wide window
        # so a run of POs still in approval does not hide the last released rate.
        history = price_history(db, store_item_id, limit=20)
        rate = float((history[0] if history else {}).get("unit_price") or 0)
        if rate <= 0:
            item = db.get(StoreItem, store_item_id)
            rate = float((item.moving_average_cost if item is not None else 0) or 0) or float((item.standard_cost if item is not None else 0) or 0)
        cache[store_item_id] = max(rate, 0.0)
    return cache[store_item_id]


def estimate_pr_value(db: Session, pr: P2PRequest) -> tuple[float, bool]:
    """(estimated value of the requisition, whether some line has no known price).
    Value = sum of quantity x unit estimate over the lines; a line with no price in
    Item Master (and no earlier PO) adds nothing and sets the flag, so a stage on
    'Some lines have no price' can catch what the amount cannot see."""
    cache: dict = {}
    total, unpriced = 0.0, False
    for line in pr.items:
        qty = float(line.quantity or 0)
        if qty <= 0:
            continue
        rate = _unit_estimate(db, line.store_item_id, cache)
        if rate <= 0:
            unpriced = True
            continue
        total += qty * rate
    return round(total, 2), unpriced


def _inr_text(v: float) -> str:
    """Rupees with Indian digit grouping, e.g. 123456 -> '1,23,456'."""
    whole = f"{int(round(v)):d}"
    if len(whole) <= 3:
        return whole
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def _same_vendor(po: P2PPurchaseOrder, quote_vendor: dict) -> bool:
    if po.vendor_id and quote_vendor.get("vendor_id"):
        return po.vendor_id == quote_vendor["vendor_id"]
    return (po.vendor_name or "").strip().lower() == (quote_vendor.get("vendor_name") or "").strip().lower()


def non_l1_lines(db: Session, pr: P2PRequest, po: P2PPurchaseOrder) -> int:
    """How many lines of the PO go to a vendor who is not the lowest (L1) quote for that line in
    the RFQ comparison. A line whose RFQ has no eligible quote, or a PO with no RFQ, is not counted
    (there is no L1 to compare with)."""
    from app.modules.p2p.models.rfq import RFQ
    from app.modules.p2p.quotation_compare import comparison

    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    if rfq is None:
        return 0
    data = comparison(db, rfq, pr)
    vendors = {v["vendor_quotation_id"]: v for v in data["vendors"]}
    rows = {r["pr_item_id"]: r for r in data["lines"]}
    n = 0
    for item in po.items:
        row = rows.get(item.pr_item_id) if item.pr_item_id else None
        l1 = vendors.get(row["l1_vendor_quotation_id"]) if row and row["l1_vendor_quotation_id"] else None
        if l1 is not None and not _same_vendor(po, l1):
            n += 1
    return n


def is_single_quotation(db: Session, po: P2PPurchaseOrder) -> bool:
    """True when the PO was not bought on a real competition: no RFQ on record, the RFQ was flagged single /
    limited (it carries a reason), or some PO line had fewer distinct vendors with an ELIGIBLE quote (not
    disqualified, rejected or expired) than Procurement › Settings › 'Minimum vendors per RFQ' asks for."""
    from app.modules.p2p.models.rfq import RFQ
    from app.modules.p2p.models.vendor_quotation import VendorQuotation
    from app.modules.p2p.quotation_compare import quote_ineligible_reason
    from app.modules.p2p.settings import get_setting

    rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
    if rfq is None:
        return True
    if rfq.is_single_quotation or (rfq.single_quotation_reason or "").strip():
        return True
    minimum = int(get_setting(db, "rfq_min_vendors") or 1)
    eligible_by_line: dict[int, set] = {}
    for vq in db.query(VendorQuotation).filter(VendorQuotation.rfq_id == rfq.id).all():
        if quote_ineligible_reason(vq, rfq) is not None:
            continue
        vendor = f"id:{vq.vendor_id}" if vq.vendor_id else f"name:{(vq.vendor_name or '').strip().lower()}"
        for qi in vq.items:
            eligible_by_line.setdefault(qi.pr_item_id, set()).add(vendor)
    lines = [i.pr_item_id for i in po.items if i.pr_item_id]
    return any(len(eligible_by_line.get(line, ())) < minimum for line in lines) if lines else len(eligible_by_line) < minimum


def rate_differs_lines(db: Session, po: P2PPurchaseOrder) -> int:
    """How many lines of a PO Accounts uploaded carry a rate other than the one awarded to the vendor on the RFQ (the quote
    line's rate after discount). Accounts types the Tally rate by hand, so the approver is told when it moved. 0 for any other PO."""
    if not po.store_release_required:
        return 0
    from app.modules.p2p.models.vendor_quotation import VendorQuotationItem

    ids = [i.vendor_quotation_item_id for i in po.items if i.vendor_quotation_item_id]
    if not ids:
        return 0
    awarded = {q.id: (q.unit_price or 0.0) * (1 - (q.discount_pct or 0.0) / 100)
               for q in db.query(VendorQuotationItem).filter(VendorQuotationItem.id.in_(ids)).all()}
    return sum(1 for i in po.items if i.vendor_quotation_item_id in awarded
               and abs((i.unit_price or 0.0) - awarded[i.vendor_quotation_item_id]) > 0.005)


def po_risk_flags(db: Session, pr: P2PRequest, po: P2PPurchaseOrder) -> dict:
    """The risk facts a PO approval is judged on: lines above the requisition, lines with a vendor
    that is not L1, single / limited quotation. Each check runs in its own savepoint, and a check that
    fails counts as a risk (the approver then looks), never as 'no risk'."""
    from app.modules.p2p.pre_po import qty_raised_lines

    def _checked(fn, default):
        try:
            with db.begin_nested():
                return fn()
        except Exception:
            logger.exception("Risk check failed for PO %s", po_label(po))
            return default

    raised = _checked(lambda: qty_raised_lines(db, po), len(po.items) or 1)
    not_l1 = _checked(lambda: non_l1_lines(db, pr, po), len(po.items) or 1)
    single = _checked(lambda: is_single_quotation(db, po), True)
    rate = _checked(lambda: rate_differs_lines(db, po), len(po.items) or 1)
    return {"qty_raised_lines": raised, "non_l1_lines": not_l1, "single_quotation": single, "rate_differs_lines": rate}


# ── Submit ───────────────────────────────────────────────────────────────

def submit_pr(db: Session, pr: P2PRequest, requester: User) -> ApprovalRequest:
    """Send a requisition into approval. If the workflow is off (or no stage
    applies) it is approved at once. Raises 422 with the reason when a stage
    has nobody to approve. Flushes, never commits."""
    seed_workflows(db)
    pr.approval_scheme = ENGINE_SCHEME
    pr.status = "submitted"
    db.flush()
    value, unpriced = estimate_pr_value(db, pr)
    title = f"Purchase requisition {pr.p2p_number}" + (f" — {pr.project_label}" if pr.project_label else "")
    if value > 0:
        title += f" — est. ₹{_inr_text(value)}" + (" (some lines unpriced)" if unpriced else "")
    req = engine.submit(
        db, PR_KEY, entity_id=pr.id, requester=requester, title=title, reference=pr.p2p_number,
        # No price at all -> no amount (not "₹0"): a stage on the amount then does not apply by accident.
        amount=value if value > 0 else None, context={**_pr_context(pr), "has_unpriced_lines": unpriced},
        branch_id=getattr(requester, "branch_id", None),
    )
    # Role event for the people who follow requisitions; the engine already told the approvers.
    from app.modules.p2p import notify as p2p_notify
    p2p_notify.pr_submitted(db, _AfterDecisionTasks(), pr, requester, req)
    return req


def po_risk_context(po: P2PPurchaseOrder, risk: dict) -> dict:
    """The PO fields of the approval context (see _PO_CONTEXT_FIELDS)."""
    return {"vendor_name": po.vendor_name, "qty_above_requisition": bool(risk["qty_raised_lines"]),
            "non_l1_award": bool(risk["non_l1_lines"]), "single_quotation": bool(risk["single_quotation"]),
            "rate_differs_from_award": bool(risk.get("rate_differs_lines"))}


def submit_po(db: Session, pr: P2PRequest, po: P2PPurchaseOrder, submitter: User) -> ApprovalRequest:
    """Send a PO into approval (PO → issued; the requisition's header status is
    rolled up from all its POs, so it shows po_raised while this one waits).
    Each PO has its own approval request. Flushes, never commits."""
    seed_workflows(db)
    pr.approval_scheme = ENGINE_SCHEME
    po.status = "issued"
    db.flush()
    title = (f"Tally PO {tally_no(po)} ({po.po_number})" if tally_no(po) else f"Purchase order {po.po_number}") + (f" — {po.vendor_name}" if po.vendor_name else "") + f" ({pr.p2p_number})"
    risk = po_risk_flags(db, pr, po)
    if risk["qty_raised_lines"]:
        title += f" — qty raised above requisition on {risk['qty_raised_lines']} line(s)"
    if risk["non_l1_lines"]:
        title += f" — vendor not L1 on {risk['non_l1_lines']} line(s)"
    if risk["single_quotation"]:
        title += " — single quotation"
    if risk.get("rate_differs_lines"):
        title += f" — rate differs from award on {risk['rate_differs_lines']} line(s)"
    # Four-eyes (2026-12-02): whoever made or uploaded the PO (Accounts' upload, the person who created it) can't approve it;
    # the buyer who submits it is barred as the requester.
    from app.modules.p2p import po_terms
    prepared = [i for i in (po.document_uploaded_by_id, po.created_by_id, po_terms.po_buyer_id(db, po)) if i]
    # Terms pages: what the approvers see is what is frozen now (an Accounts PO froze them at the buyer's Save already).
    if po.terms_submitted_at is None:
        po_terms.freeze_terms(db, po, submitter)
    req = engine.submit(
        db, PO_KEY, entity_id=po.id, requester=submitter, title=title, reference=(po_phrase(po) if tally_no(po) else po.po_number),
        amount=po.total_value, context={**_pr_context(pr), **po_risk_context(po, risk)},
        branch_id=getattr(submitter, "branch_id", None), exclude_user_ids=prepared,
    )
    # Header status = roll-up of every PO (this one now waits for approval). Run after the
    # request exists: a PO without a request would look "released" to the legacy rule.
    from app.modules.p2p import po_split
    db.flush()
    po_split.rollup_pr_status(db, pr, submitter.id, force=True)
    from app.modules.p2p import notify as p2p_notify
    p2p_notify.po_submitted(db, _AfterDecisionTasks(), pr, po, submitter, req)
    return req


def preview_po_approvers(db: Session, pr: P2PRequest, po: P2PPurchaseOrder) -> list[dict]:
    """Who will approve this PO, stage by stage, before it is sent for approval (owner, 2026-12-03: shown as soon as
    Accounts upload it). Same rules as submit_po: the purchaser is the requester, whoever made / uploaded the PO is
    left out (four-eyes). Each stage: approvers' names, or why it will be skipped / what blocks it."""
    from app.modules.p2p import po_terms
    buyer_id = po_terms.po_buyer_id(db, po)
    requester = db.get(User, buyer_id) if buyer_id else None
    if requester is None:
        return []
    risk = po_risk_flags(db, pr, po)
    prepared = sorted({i for i in (po.document_uploaded_by_id, po.created_by_id, buyer_id) if i})
    wf = engine.ensure_workflow(db, PO_KEY)
    if not wf.is_active:
        return []
    names = {u.id: (u.name or u.email) for u in db.query(User).filter(User.is_active.is_(True)).all()}
    plan = engine.plan_stages(db, wf, requester=requester, branch_id=getattr(requester, "branch_id", None),
                              context={**_pr_context(pr), **po_risk_context(po, risk), "amount": po.total_value},
                              exclude_user_ids=prepared)
    return [{
        "sequence": p["stage"].sequence, "name": p["stage"].name, "approval_mode": p["stage"].approval_mode,
        "approvers": [names.get(i, f"user #{i}") for i in p["approver_ids"]],
        "skipped": not p["approver_ids"] and p["stage"].skip_if_no_approver,
        "problem": p["problem"],
    } for p in plan]


# ── Read helpers ─────────────────────────────────────────────────────────

def pr_request(db: Session, pr_id: int) -> ApprovalRequest | None:
    return engine.latest_request(db, PR_ENTITY, pr_id)


def latest_po(db: Session, pr_id: int, *, live_only: bool = True) -> P2PPurchaseOrder | None:
    q = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.p2p_request_id == pr_id)
    if live_only:
        q = q.filter(P2PPurchaseOrder.status != "cancelled")
    return q.order_by(P2PPurchaseOrder.id.desc()).first()


def pending_po_requests(db: Session, pr_id: int) -> list[tuple[P2PPurchaseOrder, ApprovalRequest]]:
    """(PO, its pending approval request) for every live PO of the requisition
    that is waiting for a decision, oldest PO first. A requisition can have
    several at once (one per buyer / vendor), each decided on its own."""
    pos = live_pos(db, pr_id)
    if not pos:
        return []
    by_po: dict[int, ApprovalRequest] = {}
    reqs = (db.query(ApprovalRequest)
            .filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id.in_([p.id for p in pos]))
            .order_by(ApprovalRequest.id).all())
    for r in reqs:  # ascending id: the latest request of a PO wins
        by_po[r.entity_id] = r
    return [(p, by_po[p.id]) for p in pos if p.id in by_po and by_po[p.id].status == "pending"]


def po_request(db: Session, pr_id: int) -> tuple[P2PPurchaseOrder | None, ApprovalRequest | None]:
    """The PR's PO approval to show: a live PO waiting for approval (the newest),
    else the most recent PO that went through the engine, with its latest request."""
    pending = pending_po_requests(db, pr_id)
    if pending:
        return pending[-1]
    pos = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.p2p_request_id == pr_id).order_by(P2PPurchaseOrder.id.desc()).all()
    for po in pos:
        req = engine.latest_request(db, PO_ENTITY, po.id)
        if req is not None:
            return po, req
    return (pos[0] if pos else None), None


def pending_approvers(db: Session, req: ApprovalRequest | None) -> list[tuple[User, str]]:
    """(approver, stage name) for every slot of the request's current stage."""
    if req is None or req.status != "pending":
        return []
    out = []
    for s in req.steps:
        if s.sequence == req.current_sequence and s.status == "pending" and s.approver is not None:
            out.append((s.approver, s.stage_name))
    return out


def approval_info(db: Session, pr: P2PRequest, user: User | None) -> dict | None:
    """The engine approval this requisition is at, for lists and the detail
    page: the PR approval while it is submitted / returned; afterwards the PO
    approval — with several POs waiting, the one the viewer can decide (else the
    first waiting), otherwise the latest PO request, else the PR's."""
    pr_req = pr_request(db, pr.id)
    pending_pos = pending_po_requests(db, pr.id)
    po, po_req = None, None
    if pr.status in ("submitted", "returned"):
        req = pr_req
    else:
        if pending_pos:
            po, po_req = pending_pos[-1]
            if user is not None:
                for cand_po, cand_req in pending_pos:
                    out = engine.request_out(db, cand_req, user)
                    if out.get("can_decide"):
                        po, po_req = cand_po, cand_req
                        break
        else:
            po, po_req = po_request(db, pr.id)
        req = po_req or pr_req
    if req is None:
        return None
    out = engine.request_out(db, req, user)
    waiting = pending_approvers(db, req)
    return {
        "request_id": req.id, "entity_type": req.entity_type, "entity_id": req.entity_id, "status": req.status,
        "stage": waiting[0][1] if waiting else None,
        "waiting_on": [u.name or u.email for u, _ in waiting],
        "can_decide": bool(out.get("can_decide")), "can_stand_in": False,
        "can_reassign": bool(out.get("can_reassign")),
        "pr_request_id": pr_req.id if pr_req else None,
        "po_id": po.id if po_req is not None and po is not None and req is po_req else None,
        # The PO this approval is about (PO approvals only): its portal number and, once Accounts uploaded it, the Tally PO number.
        "po_number": po.po_number if po_req is not None and po is not None and req is po_req else None,
        "tally_po_number": tally_no(po) if po_req is not None and po is not None and req is po_req else None,
        # Every PO of the requisition waiting for approval, so the page can list them all.
        "pending_po_ids": [p.id for p, _ in pending_pos],
    }


def engine_party_pr_ids(user: User):
    """SELECT of requisition ids the user approves (or approved) through the
    engine — on the requisition itself or on one of its POs."""
    def _steps(entity_type: str):
        return (
            select(ApprovalRequest.entity_id)
            .join(ApprovalRequestStep, ApprovalRequestStep.request_id == ApprovalRequest.id)
            .where(ApprovalRequest.entity_type == entity_type,
                   or_(ApprovalRequestStep.approver_id == user.id, ApprovalRequestStep.decided_by_id == user.id))
        )

    po_prs = select(P2PPurchaseOrder.p2p_request_id).where(P2PPurchaseOrder.id.in_(_steps(PO_ENTITY)))
    return select(P2PRequest.id).where(or_(P2PRequest.id.in_(_steps(PR_ENTITY)), P2PRequest.id.in_(po_prs)))


def po_engine_party_pr_ids(user: User):
    """Requisition ids whose PO the user approves (or approved) through the engine."""
    steps = (
        select(ApprovalRequest.entity_id)
        .join(ApprovalRequestStep, ApprovalRequestStep.request_id == ApprovalRequest.id)
        .where(ApprovalRequest.entity_type == PO_ENTITY,
               or_(ApprovalRequestStep.approver_id == user.id, ApprovalRequestStep.decided_by_id == user.id))
    )
    return select(P2PPurchaseOrder.p2p_request_id).where(P2PPurchaseOrder.id.in_(steps))


def pr_engine_party_pr_ids(user: User):
    """Requisition ids the user approves (or approved) at PR stage through the engine."""
    return (
        select(ApprovalRequest.entity_id)
        .join(ApprovalRequestStep, ApprovalRequestStep.request_id == ApprovalRequest.id)
        .where(ApprovalRequest.entity_type == PR_ENTITY,
               or_(ApprovalRequestStep.approver_id == user.id, ApprovalRequestStep.decided_by_id == user.id))
    )


def pr_engine_approved_by_pr_ids(user: User):
    """Requisition ids on which the user APPROVED a PR-stage step through the engine (as approver,
    delegate or escalation target) - the "Approved by me" segment. Rejected / returned steps are not here."""
    return (
        select(ApprovalRequest.entity_id)
        .join(ApprovalRequestStep, ApprovalRequestStep.request_id == ApprovalRequest.id)
        .where(ApprovalRequest.entity_type == PR_ENTITY,
               ApprovalRequestStep.decided_by_id == user.id,
               ApprovalRequestStep.status == "approved")
    )


def can_act_now(db: Session, user: User, pr: P2PRequest) -> bool:
    """Delegate / escalation target / approver of the live PR step or of any live
    PO waiting for approval."""
    if engine.can_act_on_entity(db, user, PR_ENTITY, pr.id):
        return True
    return any(engine.can_act_on_entity(db, user, PO_ENTITY, po.id) for po, _ in pending_po_requests(db, pr.id))


def is_approver_user(db: Session, user: User) -> tuple[bool, bool]:
    """(is_pr_approver, is_po_approver) through the engine — someone with an
    approval step (any time) on a requisition / PO, or a current delegate."""
    pr = db.execute(pr_engine_party_pr_ids(user).limit(1)).first() is not None
    po = db.execute(po_engine_party_pr_ids(user).limit(1)).first() is not None
    return pr, po
