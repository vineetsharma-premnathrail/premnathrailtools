"""PO terms pages + Send to vendor (owner, 2026-12-01). See p2p/po_terms.py.

GET  /p2p/purchase-orders/{po_id}/terms         the two pages' values (this PO's own, else the standard text) + who may edit / submit
PUT  /p2p/purchase-orders/{po_id}/terms         the PO's buyer / Purchase head / admin change them while the PO waits for its terms
POST /p2p/purchase-orders/{po_id}/terms/submit  the buyer saves the terms (frozen) and sends the PO for approval (owner, 2026-12-02)
GET  /p2p/purchase-orders/{po_id}/terms/pdf     the uploaded Tally PO + the two pages as one PDF (stamped and signed once approved)
GET  /p2p/purchase-orders/{po_id}/vendor-mail   the draft mail (to the vendor's contacts, cc the buyer)
POST /p2p/purchase-orders/{po_id}/vendor-mail   sends it (only once the PO is approved), the PDF attached

Open / download / mail: the PO's buyer, the Purchase head, Accounts (Create / Edit on Purchase Orders) and admin. Change / submit:
the PO's buyer, the Purchase head and admin only - Accounts upload the Tally PO, the buyer owns the terms.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session, selectinload

from app.modules.p2p.po_ref import file_safe, po_label, po_phrase, tally_no
from app.core.file_headers import file_headers
from app.core.validators import EMAIL_RE
from app.db.session import get_db
from app.modules.main.models.user import User
from app.core.config import settings
from app.core.permissions import ensure_tab_action, require_app_access
from app.modules.p2p import po_split, po_terms, rfq_handoff
from app.modules.p2p.access import is_po_maker
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder

from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.po_signature import signature_status
from app.modules.p2p.po_tracking import STAGES, load_infos
from app.modules.p2p.routes.p2p_requests import _get_pr_or_404, _write_audit
from app.utils.sharepoint import download_file_content

router = APIRouter(prefix="/p2p/purchase-orders", tags=["P2P"])


class TermsPayload(BaseModel):
    fields: dict[str, str] | None = None
    sections: dict[str, str] | None = None


class VendorMailPayload(BaseModel):
    to: list[str]
    cc: list[str] = []
    subject: str
    body: str
    # Requisition line files to attach with the PO (ids from the draft's line_files); None = all of them.
    line_file_ids: list[int] | None = None


def _po_terms_gate(user: User = Depends(require_app_access("p2p"))) -> User:
    """Procurement app access plus View on Purchase Orders; who may work a PO's terms is checked per PO in _load (its buyer, the
    Purchase head, Accounts with Create / Edit on Purchase Orders, admin) plus the requisition's data scope - and who may CHANGE
    them is po_terms.may_edit_terms (buyer / Purchase head / admin), checked by the routes that change them."""
    ensure_tab_action(user, "p2p", "purchase_orders", "view")
    return user


def _who(u: User) -> str:
    return u.name or u.email


def _load(db: Session, po_id: int, user: User, *, read_only: bool = False, approver_ok: bool = False) -> tuple[P2PPurchaseOrder, str, int | None]:
    """The PO (404), its stage and its buyer; 403 unless the viewer may work its terms.
    read_only=True (the GET routes only): the Accounts people who make the PO skip the requisition data scope on a PO Accounts
    uploaded - it is their shared work and the tracker already offers it to them. Every route that changes something or sends a mail
    keeps the scope. approver_ok=True (GET terms and GET terms/pdf): a pending or past approver of this PO's approval may read what
    they sign off on, never change it."""
    po = db.get(P2PPurchaseOrder, po_id)
    if po is None:
        raise HTTPException(status_code=404, detail="Purchase order not found - it may have been removed. Refresh the page.")
    buyer_id = po_terms.po_buyer_id(db, po)
    approver = approver_ok and po_terms.is_po_approver(db, user, po)
    if po.p2p_request_id and not approver and not (read_only and po.store_release_required and is_po_maker(user)):
        _get_pr_or_404(db, po.p2p_request_id, user=user)
    if not approver and not po_terms.may_work(user, po, buyer_id):
        raise HTTPException(status_code=403, detail=(
            f"Only the purchaser of {po_phrase(po)}, the Purchase head, Accounts (Create or Edit on Procurement > Purchase Orders) or an approver "
            "of this PO can open its terms pages. Ask the purchaser or the Purchase head."))
    info = load_infos(db, [po]).get(po.id)
    return po, (info.stage if info is not None else "draft"), buyer_id


def _state(db: Session, po: P2PPurchaseOrder, stage: str, user: User, buyer_id: int | None) -> dict:
    """The terms pages for the dialog. can_edit = this viewer may change them now (the buyer's right AND the PO's state);
    can_submit = may save + send for approval now (an Accounts PO waiting for the buyer's terms); locked_reason = why not,
    in words (state or viewer); waiting_on = buyer_terms | accounts_reupload | null."""
    t = po_terms.terms_for(db, po)
    allowed = po_terms.may_edit_terms(user, po, buyer_id)
    state_ok = po_terms.terms_editable(po)
    waiting_on = getattr(po, "waiting_on", None)
    reason = po_terms.locked_reason(po, stage)
    if reason is None and not allowed:
        who = (rfq_handoff.user_label(db, buyer_id) if buyer_id else None) or "the PO's purchaser"
        reason = (f"Only {who} (the purchaser of this PO) or the Purchase head can change these terms. "
                  "You can read them, download the PO with its terms and send it to the vendor once it is approved.")
    if reason is None and allowed and state_ok and waiting_on == "buyer_terms" and not po_terms.can_send_for_approval(user):
        reason = po_terms.NO_SEND_RIGHT  # may change the terms, but not send the PO for approval
    submitted_by = getattr(po, "terms_submitted_by_id", None)
    return {
        "po_id": po.id, "po_number": po.po_number, "tally_po_number": tally_no(po), "vendor_name": po.vendor_name, "stage": stage, "stage_label": STAGES.get(stage, stage),
        "has_document": po_terms.has_document(po), "approved": po_terms.is_approved(stage),
        "sent_to_vendor_at": po.sent_to_vendor_at.isoformat() if po.sent_to_vendor_at else None,
        # In printed order: the fields (page 2), then the sections - the page 2 blocks first, General Terms (page 3) last. "page" = the
        # terms page the entry is printed on; a section's "numbered" = one clause per line, printed 01. 02. ...
        "fields": [{"key": k, "label": label, "long": long, "value": t["fields"][k], "page": 2}
                   for k, label, _d, long in po_terms.PAGE2_FIELDS],
        "sections": [{"key": k, "label": heading, "value": t["sections"][k], "page": po_terms.SECTION_PAGE[k],
                      "numbered": po_terms.SECTION_PRINT[k][1] == "numbered"} for k, heading, _d in po_terms.PAGE3_SECTIONS],
        "saved": t["saved"], "updated_by": t["updated_by"], "updated_at": t["updated_at"],
        "signature": signature_status(db, po),
        "can_edit": bool(allowed and state_ok), "can_submit": bool(allowed and state_ok and waiting_on == "buyer_terms" and po_terms.can_send_for_approval(user)),
        "waiting_on": waiting_on, "locked_reason": reason,
        "terms_submitted_at": po.terms_submitted_at.isoformat() if getattr(po, "terms_submitted_at", None) else None,
        "terms_submitted_by_name": rfq_handoff.user_label(db, submitted_by) if submitted_by else None,
    }


@router.get("/{po_id}/terms")
def get_terms(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, buyer_id = _load(db, po_id, user, read_only=True, approver_ok=True)
    return _state(db, po, stage, user, buyer_id)


def _ensure_may_edit_terms(db: Session, po: P2PPurchaseOrder, stage: str, user: User, buyer_id: int | None, what: str) -> None:
    """403 unless the viewer is the PO's buyer / Purchase head / admin; 409 (with the reason) unless the PO is in the state that
    takes terms (a draft the buyer works). Accounts may read the terms, never change them."""
    if not po_terms.may_edit_terms(user, po, buyer_id):
        who = (rfq_handoff.user_label(db, buyer_id) if buyer_id else None) or "the purchaser of this PO"
        raise HTTPException(status_code=403, detail=(
            f"Only {who} (the purchaser of {po_phrase(po)}) or the Purchase head can {what}. Accounts upload the Tally PO; the purchaser adds "
            "the terms pages. Ask the purchaser, or ask the Purchase head if the purchaser is away."))
    reason = po_terms.locked_reason(po, stage)
    if reason is not None:
        raise HTTPException(status_code=409, detail=reason)


@router.put("/{po_id}/terms")
def save_terms(po_id: int, payload: TermsPayload, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, buyer_id = _load(db, po_id, user)
    _ensure_may_edit_terms(db, po, stage, user, buyer_id, "change its terms pages")
    fields, sections = po_terms.clean_payload(payload.fields, payload.sections)
    # Requisition first, then the PO read fresh: a Save racing the submit (or the approver's return) is serialised here and the state
    # is checked again on the fresh row - the terms never change under an approval.
    po_split.lock_pr(db, po.p2p_request_id)
    po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == po_id).populate_existing().with_for_update().one()
    info = load_infos(db, [po]).get(po.id)
    stage = info.stage if info is not None else "draft"
    reason = po_terms.locked_reason(po, stage)
    if reason is not None:
        raise HTTPException(status_code=409, detail=reason)
    saved = dict(po.terms_pages or {})
    saved["fields"] = {**(saved.get("fields") or {}), **fields}
    saved["sections"] = {**(saved.get("sections") or {}), **sections}
    saved["updated_by"] = _who(user)
    saved["updated_at"] = po_terms.now_iso()
    po.terms_pages = saved
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "po_terms_saved", user, summary=f"{_who(user)} saved the terms pages of {po_phrase(po)}.")
    db.commit()
    return _state(db, po, stage, user, buyer_id)


@router.delete("/{po_id}/terms")
def remove_terms(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    """Remove the saved terms pages (owner, 2026-12-03): the PO goes back to the standard terms text until the purchaser
    saves them again. Same rights and state as Save (never while the PO is in approval or approved)."""
    po, stage, buyer_id = _load(db, po_id, user)
    _ensure_may_edit_terms(db, po, stage, user, buyer_id, "remove its terms pages")
    po_split.lock_pr(db, po.p2p_request_id)
    po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == po_id).populate_existing().with_for_update().one()
    info = load_infos(db, [po]).get(po.id)
    stage = info.stage if info is not None else "draft"
    reason = po_terms.locked_reason(po, stage)
    if reason is not None:
        raise HTTPException(status_code=409, detail=reason)
    if not po.terms_pages:
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} has no saved terms pages to remove - reload the page.")
    po.terms_pages = None
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "po_terms_removed", user, summary=f"{_who(user)} removed the saved terms pages of {po_phrase(po)}.")
    db.commit()
    return _state(db, po, stage, user, buyer_id)


@router.post("/{po_id}/terms/submit")
async def submit_terms(po_id: int, payload: TermsPayload, background_tasks: BackgroundTasks, db: Session = Depends(get_db),
                       user: User = Depends(_po_terms_gate)):
    """'Add terms pages' > Save (owner, 2026-12-02): the buyer's last step on the PO Accounts uploaded. The terms in the dialog are
    stored (every field and section is frozen into the PO as shown), and the PO - the Tally PO + these two pages - goes for
    approval at once. From then on the terms are locked. The PO's buyer, the Purchase head or an admin only (never Accounts).
    409 with the reason unless the PO waits for its buyer's terms. The approval mails go out after the commit."""
    from app.modules.p2p.routes.rfq import _queue_po_emails, _send_po_for_approval

    po, stage, buyer_id = _load(db, po_id, user)
    _ensure_may_edit_terms(db, po, stage, user, buyer_id, "save its terms pages and send it for approval")
    if not po_terms.can_send_for_approval(user):
        raise HTTPException(status_code=403, detail=po_terms.NO_SEND_RIGHT)
    fields, sections = po_terms.clean_payload(payload.fields, payload.sections)
    if getattr(po, "waiting_on", None) != "buyer_terms":
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} is not waiting for its terms pages (a PO the purchaser drafted is sent with 'Send for approval' on the PO draft). "
            "Reload the page to see where it stands."))
    # The Tally PDF the approvers will see is fingerprinted (SHA-256) and the fingerprint frozen with the terms: a file swapped after
    # approval is never stamped or mailed. Read before the lock - no await may sit between the lock and the commit.
    tally_path = po.document_sharepoint_path
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) is not configured on the server - ask IT to set SHAREPOINT_SITE_ID.")
    try:
        tally_bytes, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, tally_path or "")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=(
            f"The Tally PO file of {po_label(po)} could not be read from storage, so it can not be fingerprinted for approval. "
            "Try again in a moment; if it keeps failing ask Accounts to upload the Tally PO again.")) from exc
    tally_sha = po_terms.sha256_hex(tally_bytes)
    # Lock order as everywhere: the requisition first, then the PO read fresh - a second click or the approver's return at the same
    # moment is serialised here, and the checks run again on the fresh rows. No await between the lock and the commit.
    pr = po_split.lock_pr(db, po.p2p_request_id)
    po = (db.query(P2PPurchaseOrder).options(selectinload(P2PPurchaseOrder.items))
          .filter(P2PPurchaseOrder.id == po_id).populate_existing().with_for_update().one())
    if po.status != "draft" or getattr(po, "waiting_on", None) != "buyer_terms":
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} was already sent for approval or changed by someone else while you were saving. Reload the page to see where it stands."))
    if po.document_sharepoint_path != tally_path:
        raise HTTPException(status_code=409, detail=(
            f"Accounts replaced the Tally PO of {po_label(po)} while you were saving, so the terms were not sent. Reload the page, "
            "check the PO and the terms pages again, and Save."))
    if not po_split.is_procurement_open(pr):
        raise HTTPException(status_code=409, detail=(
            f"Requisition {pr.p2p_number} is '{pr.status.replace('_', ' ')}', so {po_phrase(po)} can't be sent for approval. "
            "Reopen or recreate the requisition first."))
    try:
        # Freeze what the dialog showed: the saved values, over the PO's own prefill, for EVERY field and section, and the Tally
        # file's fingerprint.
        po_terms.freeze_terms(db, po, user, tally_sha, extra={"fields": fields, "sections": sections})
        po.waiting_on = None
        _send_po_for_approval(db, background_tasks, pr, po, user)
        rfq = db.get(RFQ, po.rfq_id) if po.rfq_id else None
        if rfq is not None:
            rfq_handoff.recompute(db, rfq)
        _write_audit(db, pr.id, "po_terms_submitted", user,
                     summary=f"{_who(user)} saved the terms pages of {po_phrase(po)} and sent it for approval; its terms are now locked.")
        db.commit()
    except Exception:
        db.rollback()
        raise
    _queue_po_emails(background_tasks, pr, po)
    po = db.get(P2PPurchaseOrder, po_id)
    info = load_infos(db, [po]).get(po.id)
    return _state(db, po, info.stage if info is not None else "in_approval", user, buyer_id)


@router.get("/{po_id}/terms/pdf")
async def terms_pdf(po_id: int, with_terms: bool = True, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    """The PO file as it goes out: the Tally PO with its two terms pages (stamped and signed once approved). ?with_terms=false
    gives the PO alone, stamped the same way - the PO's Documents tab offers both (owner, 2026-12-09)."""
    po, _stage, _b = _load(db, po_id, user, read_only=True, approver_ok=True)
    if with_terms:
        pdf = await po_terms.merged_pdf(db, po, user)
        name = f"{file_safe(po)} with terms.pdf"
    else:
        if not po_terms.has_document(po):
            raise HTTPException(status_code=409, detail=f"{po_phrase(po)} has no uploaded PO file yet. Accounts upload the Tally PO first.")
        pdf = await po_terms.final_pdf(db, po, user, False)
        if b"%PDF" not in pdf[:1024]:
            raise HTTPException(status_code=422, detail=(
                f"The uploaded PO file '{po.document_filename}' is not a PDF, so it can't be shown here. Ask Accounts to upload the Tally PO as a PDF."))
        name = f"{file_safe(po)}.pdf"
    return Response(content=pdf, media_type="application/pdf", headers=file_headers(name, inline=False, default="purchase-order.pdf"))


MIN_REPLACE_REMARKS = 10


@router.post("/{po_id}/admin-replace-tally")
async def admin_replace_tally(po_id: int, tally_po_no: str = Form(...), remarks: str = Form(...), file: UploadFile = File(...),
                              db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    """Admin only (owner, 2026-12-10): replace the Tally PO number + PDF of a PO that is already approved, when Accounts uploaded the
    wrong one and the vendor selection itself is right. The PO keeps its portal number, lines, approval, GRNs and bills; only the Tally
    file changes. Remarks are required. The old file stays openable from the requisition's history; the new file's fingerprint
    replaces the old one so the approved PO is stamped and mailed with it. 'Sent to vendor' is cleared so the purchaser sends the
    corrected PO again. The purchaser, Accounts, the old file's uploader and the PO's approvers are told."""
    from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep
    from app.modules.p2p.approvals import PO_ENTITY
    from app.modules.p2p.routes import rfq as rfq_routes
    from app.modules.p2p.routes.rfq import _attach_tally_pdf, _check_tally_pdf, _clean_tally_ref, _upload_tally_pdf
    from app.utils.notifications import notify_user

    if user.role != "admin":
        raise HTTPException(status_code=403, detail=(
            "Only an admin can replace the Tally PO of an approved PO. Ask an admin; before approval, an approver returns the PO "
            "as a 'PO mistake' and Accounts upload the corrected one."))
    po, _stage, buyer_id = _load(db, po_id, user)
    text = (remarks or "").strip()
    if len(text) < MIN_REPLACE_REMARKS:
        raise HTTPException(status_code=422, detail=(
            f"Write the remarks - what was wrong with the uploaded Tally PO (at least {MIN_REPLACE_REMARKS} characters). "
            "They are kept on the PO's history and sent to the purchaser, Accounts and the approvers."))
    if len(text) > 1000:
        raise HTTPException(status_code=422, detail="The remarks are longer than 1000 characters - shorten them.")

    def _state_error(p: P2PPurchaseOrder) -> HTTPException | None:
        info = load_infos(db, [p]).get(p.id)
        stage = info.stage if info is not None else "draft"
        if po_terms.is_approved(stage):  # approved, with the vendor, (partly) received, closed
            return None
        if stage in ("cancelled", "rejected"):
            return HTTPException(status_code=409, detail=f"{po_phrase(p)} is {stage} - its Tally PO can't be replaced.")
        return HTTPException(status_code=409, detail=(
            f"{po_phrase(p)} is not approved yet ({STAGES.get(stage, stage).lower()}). Before approval Accounts change the Tally PO "
            "themselves: on a draft with Upload Tally PO, in approval by asking an approver to return it as a 'PO mistake'."))

    err = _state_error(po)
    if err is not None:
        raise err
    ref = _clean_tally_ref(db, tally_po_no, po.id)
    sha = await _check_tally_pdf(file)
    stored = await _upload_tally_pdf(user, po.po_number, file)
    # The upload took time: lock (requisition first, then the PO read fresh) and check again. No await from here to the commit.
    try:
        pr = po_split.lock_pr(db, po.p2p_request_id) if po.p2p_request_id else None
        po = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == po_id).populate_existing().with_for_update().one()
        err = _state_error(po)
        if err is not None:
            raise err
        ref = _clean_tally_ref(db, tally_po_no, po.id)
        if pr is None:
            raise HTTPException(status_code=409, detail=(
                f"{po_phrase(po)} has no requisition, so the old file can't be kept on a history. Ask IT to replace this file."))
    except Exception:
        db.rollback()
        try:
            await rfq_routes.delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, stored["path"])
        except Exception:
            pass
        raise

    old_ref = (po.external_ref or "").strip() or None
    old_name = po.document_filename
    old_uploader = po.document_uploaded_by_id
    was_sent = po.sent_to_vendor_at is not None
    _attach_tally_pdf(db, pr, po, user, ref, stored, sha)  # also keeps the new fingerprint, so the approved PO is stamped with it
    po.sent_to_vendor_at = None
    po.sent_to_vendor_by_id = None
    po.revision = (po.revision or 0) + 1
    change = f"Tally PO {old_ref} -> {ref}" if old_ref and old_ref.upper() != ref.upper() else f"Tally PO {ref} (same number, new file)"
    summary = (f"{_who(user)} (admin) replaced the Tally PO of the approved {po_phrase(po)}: {change}"
               + (f", file {old_name} replaced" if old_name else "") + f". Remarks: {text}"
               + (" It had been sent to the vendor - the purchaser sends the corrected PO again." if was_sent else ""))
    _write_audit(db, pr.id, "po_tally_replaced_by_admin", user, summary=summary)

    approver_ids = {uid for (uid,) in db.query(ApprovalRequestStep.decided_by_id)
                    .join(ApprovalRequest, ApprovalRequest.id == ApprovalRequestStep.request_id)
                    .filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id == po.id,
                            ApprovalRequestStep.status == "approved", ApprovalRequestStep.decided_by_id.isnot(None)).all()}
    told = ({buyer_id, old_uploader, *rfq_handoff.po_desk_user_ids(db), *approver_ids} - {None, user.id})
    resend = (" It had already been sent to the vendor: open the PO and send the corrected PO to the vendor again."
              if was_sent else " Send it to the vendor from the PO when it is due.")
    for uid in told:
        notify_user(db, uid, title=f"Tally PO of {po_phrase(po)} replaced by an admin",
                    message=(f"{_who(user)} replaced the Tally PO of the approved {po_phrase(po)} ({po.vendor_name or 'vendor'}) of "
                             f"{pr.p2p_number}: {change}. Remarks: {text}. The approval, lines and receipts are unchanged."
                             + (resend if uid == buyer_id else "")),
                    notification_type="p2p_po_tally_replaced", entity_type=PO_ENTITY, entity_id=po.id)
    db.commit()
    po = db.get(P2PPurchaseOrder, po_id)
    info = load_infos(db, [po]).get(po.id)
    return {**_state(db, po, info.stage if info is not None else "approved", user, buyer_id), "was_sent_to_vendor": was_sent}


@router.get("/{po_id}/approval-preview")
def approval_preview(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    """The PO's approvers before it is sent for approval (owner, 2026-12-03): stages with names, or the skip reason."""
    from app.modules.p2p.approvals import preview_po_approvers
    from app.modules.p2p.models.p2p_request import P2PRequest
    po, _stage, _b = _load(db, po_id, user, read_only=True, approver_ok=True)
    pr = db.get(P2PRequest, po.p2p_request_id) if po.p2p_request_id else None
    return {"stages": preview_po_approvers(db, pr, po) if pr is not None else []}


@router.get("/{po_id}/vendor-mail")
def vendor_mail_draft(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, _b = _load(db, po_id, user, read_only=True)
    return {**po_terms.draft_mail(db, po, user), "approved": po_terms.is_approved(stage), "has_document": po_terms.has_document(po),
            "sent_to_vendor_at": po.sent_to_vendor_at.isoformat() if po.sent_to_vendor_at else None}


def _emails(values: list[str], what: str) -> list[str]:
    out: list[str] = []
    for v in values:
        v = (v or "").strip()
        if not v:
            continue
        if not EMAIL_RE.match(v):
            raise HTTPException(status_code=422, detail=f"{what}: '{v}' is not a valid email address - correct it (name@company.com) or remove it.")
        if v.lower() not in {x.lower() for x in out}:
            out.append(v)
    return out


@router.post("/{po_id}/vendor-mail")
async def send_vendor_mail(po_id: int, payload: VendorMailPayload, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, _b = _load(db, po_id, user)
    if not po_terms.is_approved(stage):
        raise HTTPException(status_code=409, detail=(
            f"{po_phrase(po)} is {STAGES.get(stage, stage).lower()}. It can be sent to the vendor only after its final approval."))
    to = _emails(payload.to, "To")
    cc = _emails(payload.cc, "Cc")
    if not to:
        raise HTTPException(status_code=422, detail=(
            "Add at least one vendor email in To. If the vendor has none, add it on the vendor (Procurement > Vendors > Edit > Contact persons)."))
    if len(to) + len(cc) > 30:
        raise HTTPException(status_code=422, detail="At most 30 addresses in To and Cc together - remove some.")
    subject = (payload.subject or "").strip()
    body = (payload.body or "").strip()
    if not subject or not body:
        raise HTTPException(status_code=422, detail="Write a subject and a message before sending.")
    if len(subject) > 250 or len(body) > 20000:
        raise HTTPException(status_code=422, detail="The subject (250 characters) or the message (20000 characters) is too long - shorten it.")
    if not user.email:
        raise HTTPException(status_code=422, detail="Your user has no email address, so the mail can't be sent from your mailbox. Ask an admin to add it.")
    # An approved PO goes to the vendor only with its complete sign-off: the company stamp and the approving Director's signature on every
    # page, on the Tally file that was approved. Missing either, or a changed Tally file, is refused with what to fix (409).
    pdf = await po_terms.merged_pdf(db, po, user, strict=True)
    from app.modules.p2p.rfq_mail import MAX_ATTACH_BYTES, read_files
    rows = po_terms.po_line_file_rows(db, po)
    if payload.line_file_ids is not None:
        rows = [a for a in rows if a.id in set(payload.line_file_ids)]
    # One mail carries about 3 MB of files: the PO PDF first, the line files in what is left.
    files, skipped = (await read_files(rows, budget=max(MAX_ATTACH_BYTES - len(pdf), 0))) if rows else ([], [])
    await po_terms.send_mail(user, to, cc, subject, body, f"{file_safe(po)} with terms.pdf", pdf, extra_files=files)
    po.sent_to_vendor_at = datetime.now(timezone.utc)
    po.sent_to_vendor_by_id = user.id
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "po_sent_to_vendor", user,
                     summary=f"{_who(user)} sent {po_phrase(po)} with its terms pages to the vendor ({', '.join(to)}"
                             + (f"; cc {', '.join(cc)}" if cc else "") + ")"
                             + (f", with {len(files)} line file(s): {', '.join(f['name'] for f in files)}" if files else "")
                             + (f". Not attached (mail size limit 3 MB, or the file could not be read): {', '.join(skipped)}"
                                " - send them to the vendor separately" if skipped else "") + ".")
    db.commit()
    return {"sent_to_vendor_at": po.sent_to_vendor_at.isoformat(), "to": to, "cc": cc,
            "files": [f["name"] for f in files], "skipped_files": skipped}
