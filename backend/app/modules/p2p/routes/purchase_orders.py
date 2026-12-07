from app.modules.p2p.po_ref import po_phrase, tally_no
from app.core.like import like_escape
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.core.data_scope import apply_scope, ensure_in_scope
from app.core.permissions import ensure_feature_action, require_tab_access, require_tab_action
from app.modules.p2p.pricing import mask_for
import app.modules.p2p.access  # noqa: F401 — registers the Procurement data scopes
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.main.models.audit_log import AuditLog
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder, P2PPurchaseOrderItem
from app.modules.p2p.schemas.purchase_order import P2PPurchaseOrderUpdate, P2PPurchaseOrderResponse, P2PPurchaseOrderItemLinkPayload
from app.modules.p2p.item_link import item_category_for, purchasable_item
from app.modules.p2p.po_split import po_is_released

# POs are only ever created through the RFQ -> PO draft -> submit flow (or
# the legacy PR create-po route), both of which tie the PO to an approved PR
# and send it into PO approval (p2p/approvals.py). The old ad-hoc
# `POST /p2p/purchase-orders` created a PR-less PO outside that chain and has
# been removed.
router = APIRouter(prefix="/p2p/purchase-orders", tags=["P2P Purchase Orders"])


def _fill_invoice_qty(db: Session, pos: list[P2PPurchaseOrder], responses: list[P2PPurchaseOrderResponse]) -> None:
    """Put invoiced_qty / to_invoice_qty on every item line of `responses` (same order as `pos`): one batched pass over all the
    lines (po_reports.item_lines - vendor invoices that are not cancelled; to invoice = delivered less invoiced), not a query per PO."""
    from datetime import date

    from app.modules.p2p.routes.po_reports import item_lines

    pairs = [(it, po) for po in pos for it in po.items]
    if not pairs:
        return
    by_item = {r["po_item_id"]: r for r in item_lines(db, pairs, date.today())}
    for resp in responses:
        for line in resp.items:
            r = by_item.get(line.id)
            if r is not None:
                line.invoiced_qty, line.to_invoice_qty = r["invoiced_qty"], r["to_invoice_qty"]


def _to_response(db: Session, po: P2PPurchaseOrder) -> P2PPurchaseOrderResponse:
    resp = P2PPurchaseOrderResponse.model_validate(po)
    if po.p2p_request_id:
        pr = db.query(P2PRequest).filter(P2PRequest.id == po.p2p_request_id).first()
        resp.p2p_request_number = pr.p2p_number if pr else None
        resp.assigned_buyer_id = pr.assigned_buyer_id if pr else None
    if po.created_by_id:
        creator = db.query(User).filter(User.id == po.created_by_id).first()
        resp.created_by_name = creator.name or creator.email if creator else None
    if resp.assigned_buyer_id:
        buyer = db.query(User).filter(User.id == resp.assigned_buyer_id).first()
        resp.assigned_buyer_name = buyer.name or buyer.email if buyer else None
    return resp


@router.get("", response_model=list[P2PPurchaseOrderResponse], dependencies=[Depends(require_tab_access("p2p", "purchase_orders"))])
async def list_purchase_orders(
    status: str | None = None,
    search: str | None = None,
    p2p_request_id: int | None = None,
    order_project_id: int | None = None,
    order_project_element_id: int | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = apply_scope(db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items).selectinload(P2PPurchaseOrderItem.store_item)), user, P2PPurchaseOrder)
    if status:
        query = query.filter(P2PPurchaseOrder.status == status)
    if search:
        like = f"%{like_escape(search)}%"
        # The Tally PO number is what people type once Accounts uploaded it; the portal number still finds the PO.
        query = query.filter(or_(P2PPurchaseOrder.po_number.ilike(like, escape="\\"), P2PPurchaseOrder.external_ref.ilike(like, escape="\\")))
    if p2p_request_id:
        query = query.filter(P2PPurchaseOrder.p2p_request_id == p2p_request_id)
    # Order Project filter: POs with at least one line for the project / element.
    if order_project_element_id:
        query = query.filter(P2PPurchaseOrder.items.any(P2PPurchaseOrderItem.order_project_element_id == order_project_element_id))
    elif order_project_id:
        query = query.filter(P2PPurchaseOrder.items.any(P2PPurchaseOrderItem.order_project_id == order_project_id))
    pos = query.order_by(P2PPurchaseOrder.created_at.desc()).offset(skip).limit(limit).all()
    responses = [_to_response(db, po) for po in pos]
    _fill_invoice_qty(db, pos, responses)
    return mask_for(user, "purchase_orders", responses)


@router.get("/to-send-to-vendor")
def pos_to_send_to_vendor(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """My approved POs still to send to the vendor or, for an Accounts PO, to move to GRN (owner, 2026-12-03): the dashboard's
    "Needs your action". Only POs this user buys (the PO's purchaser); numbers, vendor and requisition only - no prices.
    Declared before /{po_id}."""
    from datetime import datetime, timedelta, timezone

    from app.modules.p2p import po_terms
    from app.modules.p2p.po_tracking import load_infos

    since = datetime.now(timezone.utc) - timedelta(days=120)
    rows = (db.query(P2PPurchaseOrder)
            .filter(P2PPurchaseOrder.status.notin_(("draft", "cancelled")), P2PPurchaseOrder.created_at >= since,
                    P2PPurchaseOrder.closed_at.is_(None),
                    P2PPurchaseOrder.sent_to_vendor_at.is_(None)
                    | (P2PPurchaseOrder.store_release_required.is_(True) & P2PPurchaseOrder.released_to_store_at.is_(None)))
            .order_by(P2PPurchaseOrder.id.desc()).limit(300).all())
    mine = [po for po in rows if po_terms.po_buyer_id(db, po) == user.id and po_terms.has_document(po)]
    if not mine:
        return []
    infos = load_infos(db, mine)
    out = []
    for po in mine:
        info = infos.get(po.id)
        if info is None or not po_terms.is_approved(info.stage):
            continue
        pr = db.get(P2PRequest, po.p2p_request_id) if po.p2p_request_id else None
        out.append({"id": po.id, "po_number": po.po_number, "tally_po_number": tally_no(po), "vendor_name": po.vendor_name,
                    "p2p_number": pr.p2p_number if pr else None, "po_date": po.po_date.isoformat() if po.po_date else None,
                    "to_send": po.sent_to_vendor_at is None,
                    "to_move": bool(po.store_release_required) and po.released_to_store_at is None})
    return out


@router.get("/{po_id}", response_model=P2PPurchaseOrderResponse, dependencies=[Depends(require_tab_access("p2p", "purchase_orders"))])
async def get_purchase_order(
    po_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items).selectinload(P2PPurchaseOrderItem.store_item)).filter(P2PPurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    ensure_in_scope(db, user, po)
    resp = _to_response(db, po)
    _fill_invoice_qty(db, [po], [resp])
    return mask_for(user, "purchase_orders", resp)


@router.patch("/{po_id}", response_model=P2PPurchaseOrderResponse, dependencies=[Depends(require_tab_action("p2p", "purchase_orders", "edit"))])
async def update_purchase_order(
    po_id: int,
    payload: P2PPurchaseOrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items)).filter(P2PPurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    ensure_in_scope(db, user, po)

    # Status used to be settable here, so a purchase user could mark a PO
    # 'issued' (or an ad-hoc PO with no PR at all) and receive/invoice it
    # with no Purchase Head / Director / Partner approval ever recorded.
    if payload.model_extra:
        raise HTTPException(
            status_code=400,
            detail=f"{', '.join(sorted(payload.model_extra))} can't be edited here — only expected delivery and delivery terms can. A PO's status changes only through submit, approval and goods receipt.",
        )

    updates = payload.model_dump(exclude_unset=True, exclude=set(payload.model_extra or {}))
    # Once the PO has left draft its approvers have signed these fields off: changing them in place would
    # skip the approval. A released PO changes only through an amendment (which re-approves it).
    if po.status != "draft":
        changed = [f for f in ("expected_delivery", "delivery_terms", "internal_order_id")
                   if f in updates and updates[f] != getattr(po, f)]
        if changed:
            names = ", ".join(f.replace("_", " ") for f in changed)
            if "internal_order_id" in changed:
                fix = ("The internal order a PO is charged to can't be changed after the PO leaves draft (amendments don't "
                       "cover it) — ask Finance to move the cost, or cancel the PO and raise a new one.")
            elif po_is_released(db, po):
                fix = "Raise an amendment on this PO (Amend PO) so the change is approved again."
            else:
                fix = "The PO is waiting for its approval — ask the approver to return it for changes, then edit it."
            raise HTTPException(status_code=409, detail=(
                f"{po_phrase(po)} is {po.status}, so {names} can't be edited directly. {fix}"))
    if updates.get("internal_order_id") and updates["internal_order_id"] != po.internal_order_id:
        from app.modules.accounts.models.internal_order import InternalOrder
        from app.modules.accounts.services.controlling import IO_POSTABLE_STATUSES, IO_STATUS_LABELS

        io = db.query(InternalOrder).filter(InternalOrder.id == updates["internal_order_id"]).first()
        if not io:
            raise HTTPException(status_code=400, detail="That internal order doesn't exist — pick it again from the list.")
        if io.status not in IO_POSTABLE_STATUSES:
            raise HTTPException(status_code=400, detail=(
                f"Internal order '{io.code} — {io.name}' is {IO_STATUS_LABELS.get(io.status, io.status)} and can't take new "
                f"purchases — pick an Open or In-progress order, or ask Finance to reopen it."))
    for field, val in updates.items():
        setattr(po, field, val)

    if updates and po.p2p_request_id:
        db.add(AuditLog(
            entity_type="p2p_request", entity_id=po.p2p_request_id, action="po_updated", performed_by_id=user.id,
            summary=f"{user.name or user.email} updated {', '.join(k.replace('_', ' ') for k in updates)} on {po_phrase(po)}.",
        ))

    db.commit()
    db.refresh(po)
    return _to_response(db, po)


@router.post("/{po_id}/items/{item_id}/link-item", response_model=P2PPurchaseOrderResponse,
             dependencies=[Depends(require_tab_action("p2p", "purchase_orders", "edit"))])
async def link_po_item_to_master(
    po_id: int,
    item_id: int,
    payload: P2PPurchaseOrderItemLinkPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """One-time link of an older PO line (raised before lines carried the
    Item Master id) to its item, so goods can be received into stock. A line
    that is already linked can't be re-pointed — the link is its identity."""
    ensure_feature_action(user, "p2p", "purchase_orders", "link_item", "edit")
    po = db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items)).filter(P2PPurchaseOrder.id == po_id).first()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    ensure_in_scope(db, user, po)
    line = next((i for i in po.items if i.id == item_id), None)
    if line is None:
        raise HTTPException(status_code=404, detail=f"Line #{item_id} is not on {po_phrase(po)}.")
    if line.store_item_id:
        raise HTTPException(status_code=409, detail=f"'{line.item_name}' is already linked to {line.item_code}. A linked line can't be changed.")
    if po.status in ("fulfilled", "cancelled"):
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} is {po.status}; nothing more can be received, so its lines don't need linking.")
    item = purchasable_item(db, payload.store_item_id, f"'{line.item_name}'")
    line.store_item_id = item.id
    line.item_category = item_category_for(db, item.id)
    if po.p2p_request_id:
        db.add(AuditLog(
            entity_type="p2p_request", entity_id=po.p2p_request_id, action="po_line_linked", performed_by_id=user.id,
            summary=f"{user.name or user.email} linked {po_phrase(po)} line '{line.item_name}' to Item Master "
                    f"{item.item_code} {item.item_name}.",
        ))
    db.commit()
    db.refresh(po)
    return _to_response(db, po)
import app.modules.p2p.reports.purchase_order  # noqa: E402,F401 — registers the managed Word PO (p2p_purchase_order)
