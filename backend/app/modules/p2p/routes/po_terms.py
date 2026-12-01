"""PO terms pages + Send to vendor (owner, 2026-12-01). See p2p/po_terms.py.

GET  /p2p/purchase-orders/{po_id}/terms        the two pages' values (this PO's own, else the Settings template)
PUT  /p2p/purchase-orders/{po_id}/terms        the buyer / Purchase head / Accounts change them for this PO
GET  /p2p/purchase-orders/{po_id}/terms/pdf    the uploaded Tally PO + the two pages as one PDF
GET  /p2p/purchase-orders/{po_id}/vendor-mail  the draft mail (to the vendor's contacts, cc the buyer)
POST /p2p/purchase-orders/{po_id}/vendor-mail  sends it (only once the PO is approved), the PDF attached
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.file_headers import file_headers
from app.core.validators import EMAIL_RE
from app.db.session import get_db
from app.modules.main.models.user import User
from app.core.permissions import require_app_access
from app.modules.p2p import po_terms
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_tracking import STAGES, load_infos
from app.modules.p2p.routes.p2p_requests import _get_pr_or_404, _write_audit

router = APIRouter(prefix="/p2p/purchase-orders", tags=["P2P"])


class TermsPayload(BaseModel):
    fields: dict[str, str] | None = None
    sections: dict[str, str] | None = None


class VendorMailPayload(BaseModel):
    to: list[str]
    cc: list[str] = []
    subject: str
    body: str


def _po_terms_gate(user: User = Depends(require_app_access("p2p"))) -> User:
    """Procurement app access; who may work a PO's terms is checked per PO in _load (its buyer, the Purchase head,
    Accounts with Create / Edit on Purchase Orders, admin) plus the requisition's data scope."""
    return user


def _who(u: User) -> str:
    return u.name or u.email


def _load(db: Session, po_id: int, user: User) -> tuple[P2PPurchaseOrder, str, int | None]:
    """The PO (404), its stage and its buyer; 403 unless the viewer may work its terms."""
    po = db.get(P2PPurchaseOrder, po_id)
    if po is None:
        raise HTTPException(status_code=404, detail="Purchase order not found - it may have been removed. Refresh the page.")
    if po.p2p_request_id:
        _get_pr_or_404(db, po.p2p_request_id, user=user)  # data scope of the requisition
    buyer_id = po_terms.po_buyer_id(db, po)
    if not po_terms.may_edit(user, po, buyer_id):
        raise HTTPException(status_code=403, detail=(
            f"Only the buyer of PO {po.po_number}, the Purchase head or Accounts (Create or Edit on Procurement > Purchase Orders) "
            "can open its terms pages and send it to the vendor."))
    info = load_infos(db, [po]).get(po.id)
    return po, (info.stage if info is not None else "draft"), buyer_id


def _state(db: Session, po: P2PPurchaseOrder, stage: str) -> dict:
    t = po_terms.terms_for(db, po)
    return {
        "po_id": po.id, "po_number": po.po_number, "vendor_name": po.vendor_name, "stage": stage, "stage_label": STAGES.get(stage, stage),
        "has_document": po_terms.has_document(po), "approved": po_terms.is_approved(stage),
        "sent_to_vendor_at": po.sent_to_vendor_at.isoformat() if po.sent_to_vendor_at else None,
        "fields": [{"key": k, "label": label, "long": long, "value": t["fields"][k]} for k, label, _d, long in po_terms.PAGE2_FIELDS],
        "sections": [{"key": k, "label": heading, "value": t["sections"][k]} for k, heading, _d in po_terms.PAGE3_SECTIONS],
        "saved": t["saved"], "updated_by": t["updated_by"], "updated_at": t["updated_at"],
    }


@router.get("/{po_id}/terms")
def get_terms(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, _b = _load(db, po_id, user)
    return _state(db, po, stage)


@router.put("/{po_id}/terms")
def save_terms(po_id: int, payload: TermsPayload, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, _b = _load(db, po_id, user)
    fields, sections = po_terms.clean_payload(payload.fields, payload.sections)
    saved = dict(po.terms_pages or {})
    saved["fields"] = {**(saved.get("fields") or {}), **fields}
    saved["sections"] = {**(saved.get("sections") or {}), **sections}
    saved["updated_by"] = _who(user)
    saved["updated_at"] = po_terms.now_iso()
    po.terms_pages = saved
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "po_terms_saved", user, summary=f"{_who(user)} saved the terms pages of PO {po.po_number}.")
    db.commit()
    return _state(db, po, stage)


@router.get("/{po_id}/terms/pdf")
async def terms_pdf(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, _stage, _b = _load(db, po_id, user)
    pdf = await po_terms.merged_pdf(db, po, user)
    name = f"{po.po_number} with terms.pdf".replace("/", "-")
    return Response(content=pdf, media_type="application/pdf", headers=file_headers(name, inline=False, default="purchase-order.pdf"))


@router.get("/{po_id}/vendor-mail")
def vendor_mail_draft(po_id: int, db: Session = Depends(get_db), user: User = Depends(_po_terms_gate)):
    po, stage, _b = _load(db, po_id, user)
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
            f"PO {po.po_number} is {STAGES.get(stage, stage).lower()}. It can be sent to the vendor only after its final approval."))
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
    pdf = await po_terms.merged_pdf(db, po, user)
    await po_terms.send_mail(user, to, cc, subject, body, f"{po.po_number} with terms.pdf".replace("/", "-"), pdf)
    po.sent_to_vendor_at = datetime.now(timezone.utc)
    po.sent_to_vendor_by_id = user.id
    if po.p2p_request_id:
        _write_audit(db, po.p2p_request_id, "po_sent_to_vendor", user,
                     summary=f"{_who(user)} sent PO {po.po_number} with its terms pages to the vendor ({', '.join(to)}"
                             + (f"; cc {', '.join(cc)}" if cc else "") + ").")
    db.commit()
    return {"sent_to_vendor_at": po.sent_to_vendor_at.isoformat(), "to": to, "cc": cc}
