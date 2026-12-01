"""Procurement data scope (app/core/data_scope.py) — the "which records" half
of authorization. Imported by every p2p route module (and the goods-receipt
routes) so the registrations exist before the first request.

    P2PRequest        own = requester · assigned = the buyer, or the buyer of any of its lines · department = the PR's department column
    P2PPurchaseOrder  own = who drafted it · assigned = the buyer of the RFQ it was ordered on (a PO with no RFQ, made before RFQs owned
                      their POs: the requisition's header buyer) · the people who make the PO in Accounts (Create on Procurement >
                      Purchase Orders) also READ every PO Accounts uploaded (store_release_required) - never write through this scope
    RFQ               own = who started it · assigned = the RFQ's own buyer (the header buyer of the requisition no longer
                      reads other buyers' RFQs, 2026-10-31) · the approvers of a reopen request (p2p_rfq_reopen) see the
                      RFQ they decide. People copied on an RFQ and the Accounts PO makers open it read-only (routes/rfq.py)
    P2PGoodsReceipt   (Store › GRN) own = who received it · assigned = who inspected it

None of these has a plant column, so plant / multi-plant scope is the owner's
plant. Approvers always see what they approve: the engine part is built into
data_scope (entity_type), and requisition approvers — PR or PO stage, engine
or the old p2p_request_approvals / p2p_request_po_approvers rows of in-flight
items — are added by pr_scope_expr / ensure_pr_in_scope below.
"""
from __future__ import annotations

from sqlalchemy import and_, false, or_, select
from sqlalchemy.orm import Query, Session

from app.core.data_scope import ensure_in_scope, in_scope, register_scoped, scope_filter
from app.core.permission_registry import can_perform
from app.modules.main.models.user import User
from app.modules.p2p.approvals import PO_ENTITY, PR_ENTITY, can_act_now, engine_party_pr_ids
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt
from app.modules.p2p.models.p2p_request import ENGINE_SCHEME, P2P_PO_APPROVER_FLAGS, P2PRequest
from app.modules.p2p.models.p2p_request_approval import P2PRequestApproval
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.p2p_request_po_approver import P2PRequestPOApprover
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff


def _bought_by(user):
    return select(P2PRequest.id).where(P2PRequest.assigned_buyer_id == user.id)


def _line_buyer_of(user):
    """Requisitions with a line bought by the user (line buyers, 2026-10-27)."""
    return P2PRequest.id.in_(select(P2PRequestItem.p2p_request_id).where(P2PRequestItem.buyer_id == user.id))


register_scoped(
    P2PRequest, "p2p", entity_type=PR_ENTITY, owner=("requested_by_id",), assigned=("assigned_buyer_id", _line_buyer_of),
    department="department", label="purchase requisition",
)
def _rfqs_of_buyer(user):
    """RFQs the user buys (one RFQ = one buyer, 2026-10-31)."""
    return select(RFQ.id).where(RFQ.buyer_id == user.id)


def is_po_maker(user) -> bool:
    """True for the people who make the PO in Accounts: Create on Procurement > Purchase Orders. Merely viewing the Purchase
    Orders list (View) opens no handed-off requisition / RFQ - only the people who work them do."""
    return user is not None and can_perform(user, "p2p", "purchase_orders", "create")


def _desk_pos(user):
    """POs Accounts uploaded, for READING only: every PO maker (Create on Purchase Orders) sees them (shared work). A
    write request (PATCH / POST / DELETE through the Purchase Orders routes, amendments, link-item) gets no pass from this - Accounts
    changes its POs only through its own routes (po-desk, the RFQ's PO-draft routes), which carry their own checks."""
    from app.core.audit_context import get_request_method

    if not is_po_maker(user) or get_request_method() not in ("GET", "HEAD"):  # no HTTP request (None) = no read pass either
        return false()
    return P2PPurchaseOrder.store_release_required.is_(True)


register_scoped(
    P2PPurchaseOrder, "p2p", entity_type=PO_ENTITY, owner=("created_by_id",),
    assigned=(lambda user: and_(P2PPurchaseOrder.rfq_id.is_(None), P2PPurchaseOrder.p2p_request_id.in_(_bought_by(user))),
              lambda user: P2PPurchaseOrder.rfq_id.in_(_rfqs_of_buyer(user)),
              _desk_pos), label="purchase order",
)
register_scoped(
    RFQ, "p2p", owner=("created_by_id",), assigned=("buyer_id",), entity_type="p2p_rfq_reopen", label="RFQ",
)
# GRNs are worked from Store › GRN & Inspection (store:grn permissions), so the
# Store data scope applies. Store's plant access (store/services/plant_access.py)
# still narrows by store location on top of this.
# Plant = the receiving store's plant, so a plant-scoped keeper sees every GRN into their plant.
if not hasattr(P2PGoodsReceipt, "plant_id"):
    from app.modules.store.access import store_plant_column

    P2PGoodsReceipt.plant_id = store_plant_column(P2PGoodsReceipt.store_location_id)
register_scoped(P2PGoodsReceipt, "store", owner=("received_by_id",), assigned=("inspected_by_id",), branch="plant_id",
                label="goods receipt")


def approver_expr(user: User):
    """Requisitions the user approves / approved, whatever the scope says."""
    parts = [
        P2PRequest.id.in_(engine_party_pr_ids(user)),
        # In-flight items from before the engine (old routing tables / columns).
        P2PRequest.approvals.any(P2PRequestApproval.approver_id == user.id),
        P2PRequest.po_approvers.any(P2PRequestPOApprover.approver_id == user.id),
        P2PRequest.approver_id == user.id,
        P2PRequest.project_head_id == user.id,
        P2PRequest.plant_head_id == user.id,
    ]
    if any(getattr(user, flag, False) for flag in P2P_PO_APPROVER_FLAGS):
        # Director / Partner / Purchase Head approve old-scheme POs still in flight.
        parts.append(and_(P2PRequest.status == "po_raised", or_(P2PRequest.approval_scheme.is_(None),
                                                                 P2PRequest.approval_scheme != ENGINE_SCHEME)))
    return or_(*parts)


def notified_expr(user: User):
    """Requisitions whose Notify list names the user (pr_notify_people.py): they may open them read-only."""
    from app.modules.p2p.models.p2p_request_notify_user import P2PRequestNotifyUser
    return and_(P2PRequest.status != "draft", P2PRequest.notify_users.any(P2PRequestNotifyUser.user_id == user.id))


def handed_off_expr():
    """Requisitions with at least one RFQ sent to Accounts (a hand-off, live or withdrawn)."""
    return P2PRequest.id.in_(select(RFQ.p2p_request_id).where(RFQ.id.in_(select(RFQVendorHandoff.rfq_id))))


def desk_expr(user: User):
    """Requisitions Accounts may read: Create on Procurement > Purchase Orders and the requisition has a hand-off."""
    return handed_off_expr() if is_po_maker(user) else false()


def desk_can_read_pr(db: Session, user: User, pr: P2PRequest) -> bool:
    """True when the user makes POs in Accounts (Create on Purchase Orders) and the requisition has an RFQ sent to Accounts (read only)."""
    if pr is None or pr.status == "draft" or not is_po_maker(user):
        return False
    return db.query(P2PRequest.id).filter(P2PRequest.id == pr.id, handed_off_expr()).first() is not None


def pr_scope_expr(db: Session, user: User):
    """SQL filter for the requisitions the user's Procurement data scope covers
    (plus the ones they approve, are notified of, or - Accounts PO makers - were sent to Accounts); None = no restriction."""
    expr = scope_filter(db, user, P2PRequest)
    return None if expr is None else or_(expr, approver_expr(user), notified_expr(user), desk_expr(user))


def scope_prs(query: Query, db: Session, user: User) -> Query:
    expr = pr_scope_expr(db, user)
    return query if expr is None else query.filter(expr)


def is_pr_approver_party(db: Session, user: User, pr: P2PRequest) -> bool:
    """True when the user approves (or may act for an approver on) the requisition or one of its POs.
    Such a user may open the documents of what they approve whoever bought it."""
    if pr is None:
        return False
    if db.query(P2PRequest.id).filter(P2PRequest.id == pr.id, approver_expr(user)).first() is not None:
        return True
    return can_act_now(db, user, pr)


def ensure_pr_in_scope(db: Session, user: User, pr: P2PRequest, *, read_only: bool = False) -> None:
    """403 with the user's scope when the requisition is outside it (approvers,
    their delegates and escalation targets always pass). read_only=True (GET
    routes only): people on its Notify list pass too — never for an action."""
    if pr is None or in_scope(db, user, pr):
        return
    if db.query(P2PRequest.id).filter(P2PRequest.id == pr.id, approver_expr(user)).first() is not None:
        return
    if can_act_now(db, user, pr):
        return
    if read_only and pr.status != "draft" and any(row.user_id == user.id for row in pr.notify_users):
        return
    if read_only and desk_can_read_pr(db, user, pr):
        return
    ensure_in_scope(db, user, pr)
