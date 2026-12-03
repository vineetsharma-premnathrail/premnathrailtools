"""Accounts makes the PO - Procurement > Purchase Orders (owner, 2026-11-26; merged into Purchase Orders 2026-11-27).
Service: p2p/po_desk.py. The URL prefix /p2p/po-desk is internal and kept.

    GET  /p2p/po-desk/queue                                       every vendor sent to Accounts (shared queue), filters + counts
    GET  /p2p/po-desk/handoffs/{id}                               one entry: terms, lines, shared files, POs, reopen request
    GET  /p2p/po-desk/handoffs/{id}/documents/{shared_id}/content a vendor file the buyer shared (opens in the browser)
    POST /p2p/po-desk/handoffs/{id}/upload-po                     upload the Tally PO (same build as the buyer's Upload PO, vendor fixed); it then waits for the buyer's terms pages
    POST /p2p/po-desk/purchase-orders/{po_id}/move-to-grn         send an approved PO to the store
    POST /p2p/po-desk/purchase-orders/{po_id}/close               short-close a PO (balance written off)

Authority = the ticks on Procurement > Purchase Orders: view = read, create = papers check + upload, edit = Move to GRN + Close.
The ticks alone decide who may work (owner rule 2026-11-14); the Accounts users list (Procurement > Settings) only decides who is told.
Reading: the people who make the PO (Create) see every entry; anyone else only the entries
of requisitions inside their own data scope."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.file_headers import file_headers, media_type_for
from app.core.permission_registry import can_feature, can_view_tab
from app.core.permissions import ensure_feature_action, ensure_tab_action
from app.db.session import get_db
from app.modules.accounts.models.vendor_document import VendorDocument
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.p2p import po_desk
from app.modules.p2p.access import ensure_pr_in_scope, is_po_maker, pr_scope_expr
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQSharedDocument
from app.modules.p2p.pricing import mask_for
from app.modules.p2p.routes.rfq import (
    _get_pr_for_rfq, _get_rfq_or_404, _perform_upload, ensure_rfq_readable, parse_upload_details,
)
from app.modules.p2p.schemas.po_desk import ClosePOPayload, MoveToGrnPayload, PapersCheckedPayload
from app.modules.p2p.schemas.purchase_order import P2PPurchaseOrderResponse
from app.utils.sharepoint import download_file_content

router = APIRouter(prefix="/p2p/po-desk", tags=["P2P - Accounts PO work"])


def _desk(action: str):
    """Dependency: the tick on Procurement > Purchase Orders (view / create / edit)."""
    def _dependency(user: User = Depends(get_current_user)) -> User:
        ensure_tab_action(user, "p2p", "purchase_orders", action)
        return user
    return _dependency


@router.get("/queue")
def desk_queue(
    state: str | None = None, search: str | None = None, vendor_id: int | None = None, buyer_id: int | None = None,
    sort: str = Query("rfq", pattern="^(rfq|sent|vendor)$"), desc: bool = False,
    skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db), user: User = Depends(_desk("view")),
):
    data = po_desk.queue(db, state=state, search=search, vendor_id=vendor_id, buyer_id=buyer_id, sort=sort, desc=desc, skip=skip, limit=limit,
                         pr_scope=pr_scope_expr(db, user))
    return mask_for(user, "purchase_orders", data)


def _detail_for(db: Session, h, user: User) -> dict:
    """Handoff detail; the shared files' names and types only for holders of the Purchase Orders 'Vendor papers sent to Accounts' switch."""
    out = po_desk.detail(db, h)
    if not can_feature(user, "p2p", "purchase_orders", "documents", "view"):
        out["documents"] = []
    return out


def _ensure_entry_readable(db: Session, h, user: User) -> None:
    """Get-by-id scope check: the people who make the PO (Create on Purchase Orders) read every entry; anyone else only an entry whose
    requisition is inside their own data scope (or that they approve / are notified of)."""
    pr = db.get(RFQ, h.rfq_id)
    pr = db.get(P2PRequest, pr.p2p_request_id) if pr is not None else None
    ensure_pr_in_scope(db, user, pr, read_only=True)


@router.get("/handoffs/{handoff_id}")
def desk_handoff(handoff_id: int, db: Session = Depends(get_db), user: User = Depends(_desk("view"))):
    h = po_desk.get_handoff_or_404(db, handoff_id)
    _ensure_entry_readable(db, h, user)
    return mask_for(user, "purchase_orders", _detail_for(db, h, user))


@router.get("/handoffs/{handoff_id}/documents/{shared_id}/content")
async def desk_document(handoff_id: int, shared_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """A vendor file the buyer shared. The people who make the PO (Create on Purchase Orders + the 'Vendor papers sent to Accounts' section)
    open it; so does anyone who may read the RFQ itself (its buyer, the Purchase head, the requisition's approvers), or a Purchase Orders
    viewer with that section whose data scope covers the requisition. The file must belong to THIS entry."""
    # The permission is decided BEFORE any lookup, so a stranger learns nothing about which entries or files exist.
    section = can_view_tab(user, "p2p", "purchase_orders") and can_feature(user, "p2p", "purchase_orders", "documents", "view")
    desk_reader = section and is_po_maker(user)
    if not desk_reader and not section:
        ensure_tab_action(user, "p2p", "rfq", "view")
        ensure_feature_action(user, "p2p", "vendors", "documents", "view")  # the same tick that opens the file on the vendor itself
    h = po_desk.get_handoff_or_404(db, handoff_id)
    doc = db.query(RFQSharedDocument).filter(RFQSharedDocument.id == shared_id, RFQSharedDocument.handoff_id == h.id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="That file was not shared on this Accounts entry - reload the page and open it from the list.")
    if not desk_reader:
        if section:
            _ensure_entry_readable(db, h, user)
        else:
            rfq = _get_rfq_or_404(db, h.rfq_id, user)
            ensure_rfq_readable(db, rfq, user)
    vd = db.get(VendorDocument, doc.vendor_document_id) if doc.vendor_document_id else None
    if vd is None or not vd.sharepoint_path:
        raise HTTPException(status_code=404, detail=(
            f"'{doc.file_name}' was removed from the vendor master after it was shared. Ask the purchaser to upload it again on the vendor "
            "(Procurement > Vendors > Documents)."))
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) isn't configured on the server - ask IT to set SHAREPOINT_SITE_ID.")
    content, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, vd.sharepoint_path)
    return Response(content=content, media_type=media_type_for(doc.file_name), headers=file_headers(doc.file_name, default="document"))


@router.post("/handoffs/{handoff_id}/papers-checked")
def desk_papers_checked(handoff_id: int, payload: PapersCheckedPayload = PapersCheckedPayload(), db: Session = Depends(get_db),
                        user: User = Depends(_desk("create"))):
    """KYC of a NEW vendor: an Accounts user - never the person who chose the vendor - confirms the GST certificate and bank proof
    match the vendor master. The PO of a new vendor can be uploaded only after this."""
    h = po_desk.mark_papers_checked(db, handoff_id, user, payload.note)
    db.commit()
    db.refresh(h)
    return mask_for(user, "purchase_orders", _detail_for(db, h, user))


@router.post("/handoffs/{handoff_id}/upload-po", response_model=P2PPurchaseOrderResponse)
async def desk_upload_po(
    handoff_id: int, background_tasks: BackgroundTasks,
    tally_po_no: str = Form(...), details: str = Form(...), file: UploadFile = File(...),
    db: Session = Depends(get_db), user: User = Depends(_desk("create")),
):
    """Upload the Tally PO of one vendor sent to Accounts. The vendor is the hand-off's quote - never picked here (vendor_id /
    vendor_tier are refused; vendor_quotation_id is accepted only if it is that quote). The PO is built exactly as the buyer's
    Upload PO builds it, but it does NOT go for approval (owner, 2026-12-02): it waits for its buyer (waiting_on = buyer_terms), who
    adds the two terms pages and sends it for approval from 'Add terms pages'. It is flagged so the store receives it only after
    Move to GRN."""
    ensure_tab_action(user, "p2p", "purchase_orders", "submit")  # kept (owner): the upload is a submit-level act, as before
    ensure_feature_action(user, "p2p", "purchase_orders", "po_document", "create")
    data = parse_upload_details(details)
    h = po_desk.get_handoff_or_404(db, handoff_id)
    rfq = _get_rfq_or_404(db, h.rfq_id, user, desk_ok=True)
    pr = _get_pr_for_rfq(db, rfq)
    po_desk.ensure_can_upload(db, h.id, rfq, user)
    if data.vendor_id or data.vendor_tier:
        raise HTTPException(status_code=422, detail=(
            f"The vendor of this PO is {h.vendor_name}, the one the purchaser sent to Accounts - don't pick another vendor here. "
            "Send the PO details without vendor_id / vendor_tier."))
    if data.vendor_quotation_id is not None and data.vendor_quotation_id != h.vendor_quotation_id:
        raise HTTPException(status_code=422, detail=(
            f"This entry is for {h.vendor_name}'s quote, but the upload names another quote. Reload the page and upload again."))
    data.vendor_quotation_id = h.vendor_quotation_id
    # The buyer fills "Delivery (days after PO)" at Send to Accounts (owner, 2026-11-30): the PO's expected delivery is the
    # PO date (today - the upload dates the PO) plus those days, and whatever the upload says is ignored. A hand-off sent
    # before that (no days) keeps the date typed at upload.
    if h.delivery_days is not None:
        data.expected_delivery = date.today() + timedelta(days=h.delivery_days)

    def _recheck(rfq_locked, _pr_locked) -> None:
        po_desk.ensure_can_upload(db, h.id, rfq_locked, user)

    return await _perform_upload(db, background_tasks, rfq, pr, user, data, tally_po_no, file, desk=True, recheck=_recheck)


@router.post("/purchase-orders/{po_id}/move-to-grn", response_model=P2PPurchaseOrderResponse)
def desk_move_to_grn(po_id: int, payload: MoveToGrnPayload = MoveToGrnPayload(), db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    """The PO's purchaser (or the Purchase head / admin) sends the approved PO to the store - checked in po_desk.move_to_grn."""
    po = po_desk.move_to_grn(db, po_id, user, payload.note)
    db.commit()
    db.refresh(po)
    resp = P2PPurchaseOrderResponse.model_validate(po)
    return mask_for(user, "purchase_orders", resp)


@router.post("/purchase-orders/{po_id}/close")
def desk_close_po(po_id: int, payload: ClosePOPayload, db: Session = Depends(get_db), user: User = Depends(_desk("edit"))):
    po, written_off = po_desk.close_po(db, po_id, user, payload.reason)
    db.commit()
    db.refresh(po)
    data = mask_for(user, "purchase_orders", P2PPurchaseOrderResponse.model_validate(po)).model_dump(mode="json")
    data["written_off"] = written_off
    return data

