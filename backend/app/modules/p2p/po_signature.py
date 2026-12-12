"""Company stamp + the approving Director's signature on the approved PO (owner, 2026-12-01 / 2026-12-02).

Once a PO has its final approval, ONE block - the company stamp (Organization > Info > Company stamp) and the signature of
the Director who gave the final approval (Organization > Info > Directors > Signature), with "Approved by <Director>,
<dd/mm/yyyy>" under it - is drawn on EVERY page of the PO that goes out: all pages of the uploaded Tally PO and both terms
pages. It is added wherever the PO is opened, downloaded or mailed to the vendor; the stored files are never changed, so moving
the position or replacing the stamp or a signature applies to every later download. Before the final approval nothing is drawn.

Where: on the Tally PO's pages the position is Procurement > Settings > "Director stamp and signature on the PO" (on / off, the
distance from the page's left and bottom edge in mm, and the width). On the terms pages the portal keeps its own fixed
sign-off spot (terms_signoff_spot): po_terms.build_docx reserves a band at the bottom INSIDE the box of every terms page, so no text
is under the block.

Which Director: the last approval step of the PO's approved request that a Director (is_partner in the database) decided. No
Director step, the PO not approved yet, or a PO file that isn't a PDF -> the file goes out unmarked, as before. A missing stamp
or a missing signature: the one that exists is drawn (the caption still prints); neither: nothing is drawn.
"""
from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.modules.p2p.po_ref import po_phrase
from app.core.settings_framework import SettingSpec, get_setting
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder

logger = logging.getLogger(__name__)

GROUP = "po_signature"
GROUP_LABEL = "Director stamp and signature on the PO"

# Terms pages (po_terms.build_docx): the box is BOX_INSET_MM from the sheet's edge; the free band at its bottom (SIGNOFF_BAND_MM
# high) is where the sign-off block is drawn.
SIGNOFF_BAND_MM = 35.0
BOX_INSET_MM = 8.5
_TERMS_BLOCK_WIDTH_MM = 60.0
_TERMS_BLOCK_MAX_HEIGHT_MM = 26.0
_TERMS_TEXT_SIDE_MM = 18.0
_PAGE_W_MM = 210.0


def setting_specs() -> list[SettingSpec]:
    return [
        SettingSpec("po_sign_enabled", GROUP, "Print the company stamp and the approving Director's signature", "bool", True,
                    help="On: once a PO is finally approved, the company stamp and the signature of the Director who approved it are "
                         "printed together on every page of the PO (the Tally PO and the two terms pages), with 'Approved by <name>, "
                         "<date>' under them. The stamp and the signatures are added in Organization > Info."),
        SettingSpec("po_sign_x_mm", GROUP, "Tally PO pages - distance from the left edge (mm)", "decimal", 135, min=0, max=400,
                    help="Where the stamp and signature block's left edge starts on the Tally PO pages, measured from the left edge "
                         "of the page. An A4 page is 210 mm wide. The terms pages have their own fixed place."),
        SettingSpec("po_sign_y_mm", GROUP, "Tally PO pages - distance from the bottom edge (mm)", "decimal", 25, min=0, max=400,
                    help="Where the block's bottom edge sits on the Tally PO pages, measured up from the bottom of the page. "
                         "An A4 page is 297 mm tall."),
        SettingSpec("po_sign_width_mm", GROUP, "Tally PO pages - block width (mm)", "decimal", 55, min=10, max=150,
                    help="The height follows the picture's shape, up to 26 mm - the same size as on the terms pages, so the "
                         "block looks the same on every page. A wider value only helps a wide, short stamp."),
    ]


# ── Which Director approved ──────────────────────────────────────────────────

def approving_partner(db: Session, po: P2PPurchaseOrder):
    """(User, decided_at) of the Director who gave the final approval of this PO, or None. Only for a finally approved request.
    The step is picked by its stage rule: the Director stage ('partner' rule) of the PO workflow - not by who happens to carry the
    Director flag today. A step whose stage can no longer be found in the stored workflow (renamed or removed since) falls back to
    a decider who is a Director now."""
    from app.modules.main.models.user import User
    from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep, ApprovalWorkflow, ApprovalWorkflowStage
    from app.modules.p2p.approvals import PO_ENTITY

    req = (db.query(ApprovalRequest)
           .filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id == po.id)
           .order_by(ApprovalRequest.id.desc()).first())
    if req is None or req.status != "approved":
        return None
    stored = (db.query(ApprovalWorkflowStage).join(ApprovalWorkflow, ApprovalWorkflow.id == ApprovalWorkflowStage.workflow_id)
              .filter(ApprovalWorkflow.key == req.workflow_key).all())
    stages = {(s.sequence, s.name): s.approver_rule for s in stored}
    by_sequence = {s.sequence: s.approver_rule for s in stored}  # a stage renamed since (Partner -> Director) is still found by its place
    rows = (db.query(User, ApprovalRequestStep)
            .join(ApprovalRequestStep, ApprovalRequestStep.decided_by_id == User.id)
            .filter(ApprovalRequestStep.request_id == req.id, ApprovalRequestStep.status == "approved")
            .order_by(ApprovalRequestStep.sequence.desc(), ApprovalRequestStep.decided_at.desc()).all())
    for user, step in rows:
        rule = stages.get((step.sequence, step.stage_name), by_sequence.get(step.sequence))
        if (rule == "partner") if rule is not None else bool(user.is_partner):
            return user, step.decided_at
    return None


def _images(db: Session, director) -> tuple[bytes | None, bytes | None]:
    """(company stamp png, the Director's signature png); either may be None."""
    from app.modules.organization.models.company_stamp import CompanyStamp
    from app.modules.organization.models.partner_signature import PartnerSignature

    stamp = db.query(CompanyStamp).order_by(CompanyStamp.id).first()
    sig = db.query(PartnerSignature).filter(PartnerSignature.user_id == director.id).first()
    return (stamp.image_png if stamp is not None else None), (sig.image_png if sig is not None else None)


def signature_status(db: Session, po: P2PPurchaseOrder) -> dict:
    """What the PO page says about the stamp and signature: {"signed_by": name|None, "note": str|None}."""
    if not get_setting(db, "p2p", "po_sign_enabled"):
        return {"signed_by": None, "note": None}
    found = approving_partner(db, po)
    if found is None:
        from app.modules.organization.models.approval import ApprovalRequest
        from app.modules.p2p.approvals import PO_ENTITY
        last = (db.query(ApprovalRequest.status).filter(ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id == po.id)
                .order_by(ApprovalRequest.id.desc()).first())
        if last is not None and last[0] == "approved":
            return {"signed_by": None, "note": "No Director approved this PO, so it carries no Director signature or company stamp."}
        return {"signed_by": None, "note": "The company stamp and the approving Director's signature are added once the PO has its final approval."}
    director, _at = found
    stamp, sig = _images(db, director)
    name = director.name or director.email
    problems = []
    if sig is None:
        problems.append(f"{name} approved this PO but has no signature saved - add it in Organization > Info > Directors.")
    if stamp is None:
        problems.append("No company stamp is saved - add it in Organization > Info > Company stamp.")
    if problems:
        return {"signed_by": name if sig is not None else None, "note": " ".join(problems)}
    return {"signed_by": name, "note": None}


# ── Drawing ──────────────────────────────────────────────────────────────────

def terms_signoff_spot() -> dict:
    """Where the sign-off block goes on the terms pages: {"x_mm", "y_mm", "width_mm", "max_height_mm"} from the page's bottom-left
    corner - right-aligned with the body text, in the band at the bottom of the box that build_docx keeps free (the caption
    prints just below the block, still inside the box)."""
    return {"x_mm": _PAGE_W_MM - _TERMS_TEXT_SIDE_MM - _TERMS_BLOCK_WIDTH_MM, "y_mm": BOX_INSET_MM + 8.0,
            "width_mm": _TERMS_BLOCK_WIDTH_MM, "max_height_mm": _TERMS_BLOCK_MAX_HEIGHT_MM}


def tally_changed_problem(po: P2PPurchaseOrder) -> str:
    return (f"{po_phrase(po)}'s Tally PDF changed after approval - the file on record is not the one the approvers saw, so it is not "
            "stamped or mailed. Ask Accounts to restore the approved Tally PDF (or raise a PO amendment if the order really changed).")


def plan(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool = False):
    """(draw, problem) for a PDF of an approved PO. draw = {"png", "caption", "x_mm", "y_mm", "width_mm", "max_height_mm"} or None when
    nothing is to be drawn; problem = what is missing for a complete sign-off (the stamp, the Director's signature, a changed Tally
    file) in words, or None. Only reads the database - the drawing itself (apply) can run in a worker thread."""
    from app.utils.pdf_signature import compose_signoff

    if not pdf or b"%PDF" not in pdf[:1024] or not get_setting(db, "p2p", "po_sign_enabled"):
        return None, None
    found = approving_partner(db, po)
    if found is None:
        return None, None
    if not terms_pages and not _tally_ok(po, pdf):
        return None, tally_changed_problem(po)
    director, decided_at = found
    name = director.name or director.email
    stamp, sig = _images(db, director)
    problems = []
    if sig is None:
        problems.append(f"{name} approved {po_phrase(po)} but has no signature saved - add it in Organization > Info > Directors.")
    if stamp is None:
        problems.append("No company stamp is saved - add it in Organization > Info > Company stamp.")
    problem = " ".join(problems) or None
    composed = compose_signoff(stamp, sig)
    if composed is None:
        return None, problem
    when = decided_at if isinstance(decided_at, datetime) else None
    draw = {"png": composed[0], "caption": f"Approved by {name}" + (f", {when.strftime('%d/%m/%Y')}" if when else "")}
    if terms_pages:
        draw.update(terms_signoff_spot())
    else:
        draw.update(x_mm=float(get_setting(db, "p2p", "po_sign_x_mm") or 0), y_mm=float(get_setting(db, "p2p", "po_sign_y_mm") or 0),
                    width_mm=float(get_setting(db, "p2p", "po_sign_width_mm") or 55),
                    # Same height cap as the terms pages, so the block is the same size on every page of the PO (owner, 2026-12-12:
                    # with no cap the square stamp came out about twice as big on the Tally page as on the terms pages).
                    max_height_mm=_TERMS_BLOCK_MAX_HEIGHT_MM)
    return draw, problem


def _tally_ok(po: P2PPurchaseOrder, pdf: bytes) -> bool:
    from app.modules.p2p import po_terms
    return po_terms.tally_matches(po, pdf)


def apply(pdf: bytes, draw: dict) -> bytes:
    """Draw the block on EVERY page (pure; no database)."""
    from app.utils.pdf_signature import stamp_pdf
    return stamp_pdf(pdf, draw["png"], pages="all", x_mm=draw["x_mm"], y_mm=draw["y_mm"], width_mm=draw["width_mm"],
                     caption=draw["caption"], max_height_mm=draw.get("max_height_mm"))


def sign_checked(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool = False) -> tuple[bytes, str | None]:
    """(pdf, problem): the PDF with the block drawn on every page, and what stopped a complete sign-off (see plan; a stamping failure
    too). A problem is logged; the plain download still goes out with whatever could be drawn, the vendor mail refuses on it."""
    draw, problem = plan(db, po, pdf, terms_pages=terms_pages)
    if draw is None:
        if problem:
            logger.warning("PO %s goes out without its Director sign-off: %s", po.po_number, problem)
        return pdf, problem
    try:
        out = apply(pdf, draw)
    except Exception:  # a damaged / encrypted PDF
        logger.exception("Could not stamp the Director sign-off on PO %s", po.po_number)
        return pdf, f"{po_phrase(po)}'s PDF could not be stamped with the Director sign-off - try again, or ask Accounts to upload the Tally PDF again."
    if problem:
        logger.warning("PO %s goes out with an incomplete Director sign-off: %s", po.po_number, problem)
    return out, problem


async def sign_checked_async(db: Session, po: P2PPurchaseOrder, pdf: bytes, *, terms_pages: bool = False) -> tuple[bytes, str | None]:
    """sign_checked with the PDF work in a worker thread (the event loop serves every request): the database is read here, the
    stamping runs in the pool."""
    from starlette.concurrency import run_in_threadpool

    draw, problem = plan(db, po, pdf, terms_pages=terms_pages)
    if draw is None:
        if problem:
            logger.warning("PO %s goes out without its Director sign-off: %s", po.po_number, problem)
        return pdf, problem
    try:
        out = await run_in_threadpool(apply, pdf, draw)
    except Exception:
        logger.exception("Could not stamp the Director sign-off on PO %s", po.po_number)
        return pdf, f"{po_phrase(po)}'s PDF could not be stamped with the Director sign-off - try again, or ask Accounts to upload the Tally PDF again."
    if problem:
        logger.warning("PO %s goes out with an incomplete Director sign-off: %s", po.po_number, problem)
    return out, problem


def sign(db: Session, po: P2PPurchaseOrder, pdf: bytes) -> bytes:
    """The Tally PO PDF with the stamp + signature block on EVERY page, at the position of Procurement > Settings; the same bytes when
    there is nothing to draw (or the Tally file is not the one that was approved)."""
    return sign_checked(db, po, pdf)[0]


def sign_terms(db: Session, po: P2PPurchaseOrder, pdf: bytes) -> bytes:
    """The terms pages PDF with the same block on EVERY page, at the portal's fixed sign-off spot."""
    return sign_checked(db, po, pdf, terms_pages=True)[0]
