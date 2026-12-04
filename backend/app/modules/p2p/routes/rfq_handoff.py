"""Send to Accounts, Back to quotes and Ask to reopen (owner, 2026-11-26). Service: p2p/rfq_handoff.py, p2p/rfq_reopen.py.

    GET  /p2p/rfqs/{id}/send-to-accounts/preview        what would be sent: awarded vendors, lines, files, required papers
    POST /p2p/rfqs/{id}/send-to-accounts                hand the awarded vendors to Accounts (+ mail with the vendor files)
    POST /p2p/rfqs/{id}/handoffs/{hid}/resend-mail      mail Accounts again (after fixing a mailbox)
    POST /p2p/rfqs/{id}/back-to-quotes                  before Send to Accounts: clear the awards, no approval
    POST /p2p/rfqs/{id}/admin-revert-awards             admin only, any stage: clear the awards (cancels POs, withdraws hand-offs)
    GET  /p2p/rfqs/{id}/reopen-requests                 requests to take vendors back from Accounts
    POST /p2p/rfqs/{id}/reopen-requests                 ask (decided on the approval engine: Accounts, then the RFQ's buyer)
    POST /p2p/rfqs/{id}/reopen-requests/{rid}/withdraw  the person who asked takes it back
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import ensure_feature_action
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.p2p import po_split, rfq_handoff, rfq_reopen
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.models.rfq_reopen_request import RFQReopenRequest
from app.modules.p2p.pricing import mask_for
from app.modules.p2p.quotation_compare import awarded_qty_of
from app.modules.p2p.routes.rfq import (
    _get_pr_for_rfq, _get_rfq_or_404, _p2p_tab, _reload_rfq, _to_response, ensure_rfq_owner, ensure_rfq_readable,
)
from app.modules.p2p.schemas.rfq import (
    BackToQuotesPayload, RFQMailOut, RFQResponse, RFQSendToAccountsResponse, ReopenRequestPayload, SendToAccountsPayload,
)
from app.utils.notifications import notify_user

router = APIRouter(prefix="/p2p/rfqs", tags=["P2P - Send to Accounts"])

_EPS = 1e-6
_MAIL_RANK = {"sent": 0, "links_only": 1, "partial": 2, "failed": 3}


@router.get("/{rfq_id}/send-to-accounts/preview")
def send_to_accounts_preview(rfq_id: int, db: Session = Depends(get_db), user: User = Depends(_p2p_tab("rfq", "view"))):
    ensure_feature_action(user, "p2p", "rfq", "send_to_accounts", "view")
    rfq = _get_rfq_or_404(db, rfq_id, user)
    ensure_rfq_readable(db, rfq, user)
    return mask_for(user, "rfq", rfq_handoff.preview(db, rfq))


@router.post("/{rfq_id}/send-to-accounts", response_model=RFQSendToAccountsResponse)
async def send_to_accounts(rfq_id: int, payload: SendToAccountsPayload, db: Session = Depends(get_db),
                           user: User = Depends(_p2p_tab("rfq", "edit"))):
    """Hand the awarded vendors to Accounts. Under the requisition lock (no await between lock and commit): the hand-offs, the file
    snapshot, the audit and the stage are written together; the mail and the Teams / bell notices follow, and a mail failure is kept
    on the hand-off - it never undoes the send."""
    ensure_feature_action(user, "p2p", "rfq", "send_to_accounts", "edit")
    rfq = _get_rfq_or_404(db, rfq_id, user)
    ensure_rfq_owner(db, rfq, user, "send to Accounts")
    pr = _get_pr_for_rfq(db, rfq)
    pr = po_split.lock_pr(db, pr.id)
    rfq = _reload_rfq(db, rfq.id)
    requested = [{"vendor_quotation_id": v.vendor_quotation_id, "document_ids": v.document_ids, "note": v.note, "delivery_days": v.delivery_days} for v in payload.vendors]
    try:
        handoffs = rfq_handoff.create_handoffs(db, rfq, pr, requested, payload.note, user)
        rfq_handoff.tell_desk(db, rfq, pr, handoffs, user)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=(
            "Another change was saved at the same moment (for example the same vendor sent by someone else). "
            "Reload the RFQ to see where it stands, then send again if the vendor is still waiting.")) from exc
    worst, last_error = "sent", None
    for h in handoffs:
        status, error = await rfq_handoff.send_desk_mail(db, rfq, pr, h, user)
        if _MAIL_RANK.get(status, 0) >= _MAIL_RANK[worst]:
            worst, last_error = status, error
    db.refresh(rfq)
    out = RFQSendToAccountsResponse(**dict(_to_response(db, rfq)),
                                    mail=RFQMailOut(status=worst, message=rfq_handoff.mail_message(worst, last_error)))
    return mask_for(user, "rfq", out)


@router.post("/{rfq_id}/handoffs/{handoff_id}/resend-mail")
async def resend_handoff_mail(rfq_id: int, handoff_id: int, db: Session = Depends(get_db),
                              user: User = Depends(_p2p_tab("rfq", "edit"))):
    ensure_feature_action(user, "p2p", "rfq", "send_to_accounts", "edit")
    rfq = _get_rfq_or_404(db, rfq_id, user)
    ensure_rfq_owner(db, rfq, user, "resend the Accounts mail of")
    h = db.query(RFQVendorHandoff).filter(RFQVendorHandoff.id == handoff_id, RFQVendorHandoff.rfq_id == rfq.id).first()
    if h is None:
        raise HTTPException(status_code=404, detail="That vendor was not sent to Accounts from this RFQ - reload the page.")
    if h.withdrawn_at is not None:
        raise HTTPException(status_code=409, detail=(
            f"{h.vendor_name} was taken back from Accounts, so there is nobody to mail. Send it to Accounts again first."))
    pr = _get_pr_for_rfq(db, rfq)
    status, error = await rfq_handoff.send_desk_mail(db, rfq, pr, h, user)
    return {"mail_status": status, "mail_error": error}


@router.post("/{rfq_id}/back-to-quotes", response_model=RFQResponse)
def back_to_quotes(rfq_id: int, payload: BackToQuotesPayload, db: Session = Depends(get_db),
                   user: User = Depends(_p2p_tab("rfq", "edit"))):
    """Before Send to Accounts: take the awards of all vendors (or of the given quotes) back to the quotes, no approval. A vendor that is
    already with Accounts is refused (that is 'Ask to reopen'); so is quantity already on a live PO."""
    ensure_feature_action(user, "p2p", "rfq", "award", "edit")
    rfq = _get_rfq_or_404(db, rfq_id, user)
    ensure_rfq_owner(db, rfq, user, "take the awards back on")
    reason = (payload.reason or "").strip()
    if len(reason) < 5:
        raise HTTPException(status_code=422, detail="Write why the awards are taken back (at least 5 characters) - it is kept on the RFQ's history.")
    pr = _get_pr_for_rfq(db, rfq)
    pr = po_split.lock_pr(db, pr.id)
    rfq = _reload_rfq(db, rfq.id)
    quotes = {vq.id: vq for vq in rfq.vendor_quotations}
    if payload.vendor_quotation_ids is not None:
        for vqid in payload.vendor_quotation_ids:
            if vqid not in quotes:
                raise HTTPException(status_code=422, detail=f"Quotation #{vqid} is not on RFQ {rfq.rfq_number} - reload the page and pick again.")
        targets = [quotes[i] for i in dict.fromkeys(payload.vendor_quotation_ids)]
    else:
        targets = list(quotes.values())
    targets = [vq for vq in targets if any(awarded_qty_of(qi) > _EPS for qi in vq.items)]
    if not targets:
        raise HTTPException(status_code=409, detail=f"Nothing is awarded on RFQ {rfq.rfq_number}{'' if payload.vendor_quotation_ids is None else ' to those vendors'} - there is nothing to take back.")
    for vq in targets:
        h = rfq_handoff.live_handoff(db, rfq.id, vq.id)
        if h is not None:
            raise HTTPException(status_code=409, detail=(
                f"{vq.vendor_name} is already with Accounts - use 'Ask to reopen' (needs Accounts' and the purchaser's approval)."))
    on_po = rfq_handoff.live_po_qty_by_quote_line(db, [qi.id for vq in targets for qi in vq.items])
    for vq in targets:
        placed = sum(on_po.get(qi.id, 0.0) for qi in vq.items)
        if placed > _EPS:
            raise HTTPException(status_code=409, detail=(
                f"{placed:g} of {vq.vendor_name}'s award is already on a PO. Cancel or discard that PO first - then take the award back."))
    names = ", ".join(vq.vendor_name for vq in targets)
    for vq in targets:
        rfq_reopen._clear_awards(vq)
    rfq_handoff.audit(db, rfq, "awards_cleared", user,
                      f"{user.name or user.email} took the awards of {names} back to the quotes on RFQ '{rfq.rfq_number}': {reason}")
    rfq_handoff.recompute(db, rfq)
    if rfq.buyer_id and rfq.buyer_id != user.id:
        notify_user(db, user_id=rfq.buyer_id, title=f"Awards of RFQ {rfq.rfq_number} taken back",
                    message=f"{user.name or user.email} took the awards of {names} back to the quotes on RFQ {rfq.rfq_number}. Reason: {reason}",
                    notification_type="p2p_rfq_awards_cleared", entity_type="rfq", entity_id=rfq.id)
    db.commit()
    db.refresh(rfq)
    return mask_for(user, "rfq", _to_response(db, rfq))


@router.post("/{rfq_id}/admin-revert-awards", response_model=RFQResponse)
def admin_revert_awards(rfq_id: int, payload: BackToQuotesPayload, db: Session = Depends(get_db),
                        user: User = Depends(_p2p_tab("rfq", "view"))):
    """Admin only (owner, 2026-12-04): revert the awards at any stage, no approval - also after Send to Accounts or after a PO
    was made (its PO is cancelled). The RFQ goes back to Vendor selection for its purchaser to quote and award again."""
    rfq = _get_rfq_or_404(db, rfq_id, user)
    pr = _get_pr_for_rfq(db, rfq)
    pr = po_split.lock_pr(db, pr.id)
    rfq = _reload_rfq(db, rfq.id)
    rfq_reopen.admin_revert_awards(db, rfq, pr, user, payload.vendor_quotation_ids, payload.reason)
    db.commit()
    db.refresh(rfq)
    return mask_for(user, "rfq", _to_response(db, rfq))


@router.get("/{rfq_id}/reopen-requests")
def list_reopen_requests(rfq_id: int, db: Session = Depends(get_db), user: User = Depends(_p2p_tab("rfq", "view"))):
    rfq = _get_rfq_or_404(db, rfq_id, user, read_only=True)
    ensure_rfq_readable(db, rfq, user)
    rows = db.query(RFQReopenRequest).filter(RFQReopenRequest.rfq_id == rfq.id).order_by(RFQReopenRequest.id.desc()).all()
    return [rfq_reopen.request_out(db, r) for r in rows]


@router.post("/{rfq_id}/reopen-requests")
def create_reopen_request(rfq_id: int, payload: ReopenRequestPayload, db: Session = Depends(get_db),
                          user: User = Depends(_p2p_tab("rfq", "view"))):
    """Ask to take vendors back from Accounts. The RFQ's buyer (with the feature) or Accounts (Edit on Purchase Orders) may ask; the other party and
    the buyer / Accounts approve on the approval engine. Nothing changes until it is approved."""
    rfq = _get_rfq_or_404(db, rfq_id, user, desk_ok=True)
    pr = _get_pr_for_rfq(db, rfq)
    pr = po_split.lock_pr(db, pr.id)
    rfq = _reload_rfq(db, rfq.id)
    row = rfq_reopen.request_reopen(db, rfq, user, payload.vendor_quotation_ids, payload.reason)
    db.commit()
    db.refresh(row)
    return rfq_reopen.request_out(db, row)


@router.post("/{rfq_id}/reopen-requests/{request_id}/withdraw")
def withdraw_reopen_request(rfq_id: int, request_id: int, db: Session = Depends(get_db),
                            user: User = Depends(_p2p_tab("rfq", "view"))):
    rfq = _get_rfq_or_404(db, rfq_id, user, desk_ok=True)
    row = rfq_reopen.withdraw(db, rfq, request_id, user)
    db.commit()
    db.refresh(row)
    return rfq_reopen.request_out(db, row)

