"""PO terms pages (owner, 2026-12-01): the two pages of the company's standard PO (PO STD. 1) - page 2 the commercial
terms (taxes, freight, payment, delivery, warranty, LD ...), page 3 force majeure, cancellation, acceptance and the
general terms - added behind the Tally PO that Accounts upload.

* Every PO starts from the standard text below (owner, 2026-12-02: not a Procurement setting any more), with its own
  PO number, date and, from the awarded quote and the buyer's delivery days, the payment terms and the delivery period.
* The buyer step (owner, 2026-12-02): Accounts upload the Tally PO, it WAITS for its buyer (waiting_on = buyer_terms); the
  buyer changes any field or text for that PO only and saves - the terms are then frozen into
  p2p_purchase_orders.terms_pages and the PO goes for approval. From then on (in approval and after) the terms are locked:
  what the approvers approve is what goes to the vendor. A PO returned as a PR mistake / withdrawn unlocks them again.
  Who edits: the PO's buyer, the Purchase head or an admin - never Accounts (they may open, download and mail).
* "Download PO with terms" = the uploaded Tally PO + these two pages as one PDF (po_terms.final_pdf; once the PO is approved
  the company stamp and the approving Director's signature are drawn on every page, p2p/po_signature.py). The pages are
  built as a Word file in the company's own PO format (no letterhead, a thin box per page) and turned into PDF by SharePoint
  (same engine as Word Online).
* "Send to vendor" (only once the PO is approved) mails that PDF from the buyer's mailbox after the buyer has seen and,
  if wanted, changed the draft mail.
"""
from __future__ import annotations

import base64
import hashlib
import io
import threading
import zipfile
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from html import escape

import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.modules.p2p.po_ref import file_safe, po_phrase
from app.core.config import settings
from app.core.permission_registry import can_perform
from app.modules.main.models.user import User
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_split import can_work_all_lines
from app.modules.p2p.po_tracking import RELEASED_STAGES, STAGES

# The company's real PO format (owner, 2026-12-02), pages 2 and 3 behind the Tally PO. The order below is the printed order, and
# the order of the edit popup. Page 2 = "Commercial Terms and Conditions: -" (the fields up to Jurisdiction, a blank line, then Weighment
# Terms ... Documents, then the sections test_certificates / force_majeure / cancellation / acceptance); page 3 = "General Terms-".
# Stored terms keep working: the keys never changed meaning, and a key a saved PO lacks (test_certificates) falls back to its default.

# Page 2 - one field each: (key, label, default, long text?). "documents" holds the numbered list printed under
# "Documents: following documents to be provided at the time of delivery." (one document per line).
PAGE2_FIELDS: list[tuple[str, str, str, bool]] = [
    ("taxes", "Taxes", "As Applicable", False),
    ("pf_charges", "P&F Charges", "Nil", False),
    ("freight", "Freight", "To Pay Basis", False),
    ("transit_insurance", "Transit Insurance", "", False),
    ("payment_terms", "Payment terms", "", True),
    ("delivery", "Delivery period/terms", "", False),
    ("mode_of_despatch", "Mode of Desp", "By Road", False),
    ("warranty", "Guarantee/Warranty",
     "The Supplier shall be bound to repair/replace free of cost of materials/goods/assets/services processed and supplied by him, "
     "which become defective due to faulty design, material or workmanship or any other reason within 12 months from the date of "
     "completion of final installation & commissioning or 18 months from the date of delivery (unless otherwise mentioned separately) "
     "whichever is earlier. In all such cases, To and From Freight and insurance charges will be in the supplier's account.", True),
    ("quality", "Quality", "As per manufacturer standard norms.", False),
    ("inspection", "Inspection", "At our site.", False),
    ("rejection", "Rejection",
     "Buyer should communicate within 15 days to the supplier for any supplied goods deviations / defects. Where the defects cannot be "
     "noticed by the buyer immediately but only on utilizing the goods in the manufacturing process, the supplier should give free "
     "replacement for the same.", True),
    ("jurisdiction", "Jurisdiction", "Faridabad", False),
    ("weighment_terms", "Weighment Terms", "", False),
    ("ld_charges", "LD Charges",
     "In the event of any delay in executing the supply of ordered items, the standard L.D. shall be applicable. Deduction to the extent "
     "of 1% (one percent) of the order total value for every three days' delay from delivery schedule or part thereof shall be levied on "
     "undelivered portion of the supply. The deduction of L.D. shall be restricted to a maximum of 10% of the total order value.", True),
    ("risk_purchase", "Risk Purchase",
     "In case it is discovered at any stage that the supplier has failed to supply any item / parts towards the purpose of this order, "
     "the buyer reserves the right to purchase short-supplied goods from other sources at the supplier's cost and risk if the supplier "
     "fails to make good the deficiency immediately on being informed of this.", True),
    ("documents", "Documents (to be provided at the time of delivery) - one per line",
     "Original tax invoice.\nOriginal for Buyer copy.\nGuarantee/Warrantee Certificates (If Any)\nL/R Copy. (If Any)", True),
]

# Headed blocks, one clause per line: (key, heading in the edit popup, default). The printed title and style of each is in
# SECTION_PRINT; SECTION_PAGE says which terms page it is printed on. Listed in printed order: the page 2 blocks first.
PAGE3_SECTIONS: list[tuple[str, str, str]] = [
    ("test_certificates", "Test certificates and invoice instructions - one per line",
     "Please send 2 (two) copies of invoices for payment purposes viz. \"Original for buyer\" for claiming GST credit and one extra copy for record.\n"
     "Please mention purchase /work order no., item code description, Qty, Unit, HSN / SAC of the item in the invoice.\n"
     "Unit of measurement in challan/invoice should be strictly as per purchase order/work order.\n"
     "Please provide a signed copy of Performa invoice with mentioning HSN code."),
    ("force_majeure", "Force majeure",
     "The delivery period is subject to force majeure conditions which are beyond the buyer's control and shall include war, war like "
     "operation, strike or lockout at the buyer's or at their sub-suppliers works in India, riots, civil commotion, pestilence, epidemic, "
     "earthquake, fire, storm, floods, restraint, embargo on shipping, detention of railways, acts of state, any governmental action "
     "whether of state or central government and such other like acts of god / or state which will affect the manufacture and "
     "processing of the machinery and equipment covered by the specifications of supplies under this order. In case the fulfilment of "
     "the contractual obligations by the seller is hindered or disturbed by a pandemic or the consequences thereof (such as respective "
     "regulative acts of government, limitations with regard to travel, transport and logistics, closing down of manufacturing "
     "facilities, interruptions of manufacturing chains, etc.), the seller is entitled to declare force majeure as provided in this clause."),
    ("cancellation", "Cancellation / termination - one clause per line",
     "The buyer reserves the right to cancel / terminate this purchase order or any part thereof without assigning any reasons or becoming "
     "liable in any way in such cancellation by giving prior notice to the seller.\n"
     "The buyer shall be entitled to rescind the agreement wholly or in part by a written notice to the seller, if they fail to comply "
     "with the terms of the purchase order or the seller fails to deliver the goods on time and / or replace the rejected goods promptly.\n"
     "The buyer has full liberty to short close the order with prior intimation to the seller by email and / or registered post."),
    ("acceptance", "Acceptance of order",
     "This order expressly becomes a binding contract of the terms set herein when it is accepted by the seller. The seller shall sign and "
     "return the acceptance copy of the order within 3-7 days of receipt of this purchase order. This order will be considered accepted "
     "by you unconditionally, if not acknowledged within 7 days from the date of order."),
    ("general_terms", "General Terms (page 3) - one clause per line",
     "Time is the essence of this order and delivery must be made as per delivery schedules unless otherwise deferred by us in writing.\n"
     "In the event the supplier fails to deliver the goods of the ordered quality or delivers different and / or sub-standard make / quality, "
     "the company reserves the right to reject the material and inform the supplier to lift the material from our stores at his own cost. "
     "Incoming freight, if any, paid for these shall also be recovered. Breakage / loss if any during transit due to poor packing or "
     "handling shall be to the supplier's account.\n"
     "Please ensure that separate invoices are raised for each delivery challan / P.O. and submitted in duplicate along with delivery of the goods.\n"
     "Please mention our Purchase Order No. in all your correspondence and invoices & delivery challans for prompt action.\n"
     "Please ensure that your GST / TAN numbers are mentioned on your invoices.\n"
     "Arbitration: All disputes or differences whatsoever arising between the parties out of or in relation to this work order / purchase "
     "order shall be settled amicably. If the parties are unable to solve them amicably, the same shall be finalised by arbitration and "
     "conciliation; the award shall be final and binding on the parties. All disputes are subject to Faridabad jurisdiction.\n"
     "No use of Hexavalent Chromium is made in the production of products supplied to Premnath.\n"
     "Supplier should send Order Confirmation within 2 days after receipt of our Purchase Order.\n"
     "Delivery Challans and Invoices should indicate the Item Code and Purchase Order reference.\n"
     "The supplier should not modify, revise and / or vary the price of the goods.\n"
     "The buyer is not liable to pay interest on any overdue amount unless it has been specifically agreed in writing before commencement of supplies.\n"
     "Dispatch clearance to be taken from the buyer before material dispatches.\n"
     "The supplier shall dispatch all goods through the authorized carriers of the buyer's choice.\n"
     "Wherever insurance is required by the buyer, the seller should arrange insurance as instructed by the buyer.\n"
     "Goods shall be deemed to be delivered only when the goods are taken delivery of, and the seller shall be liable for any damage, "
     "destruction, deterioration and / or loss of the goods until then.\n"
     "Goods rejected for not conforming to the specifications or standards of the order shall be replaced free of cost by the supplier.\n"
     "The supplier shall not disclose any technical or commercial information to any third party, including the vendors and other "
     "customers of the supplier.\n"
     "Materials are to be strictly supplied in accordance with the Order. Any excess supplies over the PO open quantities or items "
     "supplied without a valid purchase order are automatically rejected and are to be collected by the supplier at his own cost."),
]

# The terms page each section is printed on (the edit popup shows a section under its page).
SECTION_PAGE: dict[str, int] = {"test_certificates": 2, "force_majeure": 2, "cancellation": 2, "acceptance": 2, "general_terms": 3}
# How a section prints: (printed title, style). numbered = the title on its own line, then "01." "02." one clause per line;
# inline = "Title: text" on one line, long text wrapping under it.
SECTION_PRINT: dict[str, tuple[str, str]] = {
    "test_certificates": ("Test Certificate/Material Test Certificate/Inspection reports must be submitted along with consignment.", "numbered"),
    "force_majeure": ("Force majeure: -", "inline"),
    "cancellation": ("Cancellation/termination:", "numbered"),
    "acceptance": ("Acceptance of order:", "inline"),
    "general_terms": ("", "numbered"),
}
# The printed order of page 2: ("field", key) | ("section", key) | ("documents",) | ("blank",); page 3 is the heading + general_terms.
PAGE2_TITLE = "Commercial Terms and Conditions: -"
PAGE3_TITLE = "General Terms-"
DOCUMENTS_INTRO = "following documents to be provided at the time of delivery."
_FIELDS_BEFORE_BLANK = ("taxes", "pf_charges", "freight", "transit_insurance", "payment_terms", "delivery", "mode_of_despatch", "warranty",
                        "quality", "inspection", "rejection", "jurisdiction")
_FIELDS_AFTER_BLANK = ("weighment_terms", "ld_charges", "risk_purchase")


# Filled from the PO itself when the PO has no saved terms yet.
_FROM_PO = {"payment_terms", "delivery"}


_DEFAULTS = {k: d for k, _l, d, _long in PAGE2_FIELDS} | {k: d for k, _h, d in PAGE3_SECTIONS}


# ── Who may do what ─────────────────────────────────────────────────────────

def po_buyer_id(db: Session, po: P2PPurchaseOrder) -> int | None:
    """The PO's buyer. A PO Accounts uploaded (store_release_required): the RFQ's buyer, else whoever sent this vendor to
    Accounts, else whoever started the RFQ - never the Accounts user who uploaded it (po.created_by_id); None when there is
    nobody. Any other PO: the RFQ's buyer / starter, else who raised the PO."""
    from app.modules.p2p.models.rfq import RFQ
    from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff

    accounts_po = bool(po.store_release_required)
    row = db.query(RFQ.buyer_id, RFQ.created_by_id).filter(RFQ.id == po.rfq_id).first() if po.rfq_id else None
    if row is not None and row[0]:
        return row[0]
    if accounts_po and po.rfq_id and po.vendor_quotation_id:
        sent_by = (db.query(RFQVendorHandoff.sent_by_id)
                   .filter(RFQVendorHandoff.rfq_id == po.rfq_id, RFQVendorHandoff.vendor_quotation_id == po.vendor_quotation_id,
                           RFQVendorHandoff.sent_by_id.isnot(None))
                   .order_by(RFQVendorHandoff.withdrawn_at.isnot(None), RFQVendorHandoff.id.desc()).first())
        if sent_by is not None:
            return sent_by[0]
    if row is not None and row[1]:
        return row[1]
    return None if accounts_po else po.created_by_id


def may_work(user: User, po: P2PPurchaseOrder, buyer_id: int | None) -> bool:
    """Who may OPEN the terms pages, download the PO with its terms and send it to the vendor: the PO's buyer, the Purchase
    head, Accounts (Create / Edit on Purchase Orders) or an admin. Opening is not editing: see may_edit_terms."""
    return (user.role == "admin" or user.id == buyer_id or can_work_all_lines(user)
            or can_perform(user, "p2p", "purchase_orders", "create") or can_perform(user, "p2p", "purchase_orders", "edit"))


def may_edit_terms(user: User, po: P2PPurchaseOrder, buyer_id: int | None) -> bool:
    """Who may CHANGE the terms and send the PO for approval: the PO's buyer, the Purchase head (All buyers' lines) or an admin.
    Never Accounts by their Create / Edit on Purchase Orders - the buyer owns the terms."""
    return user.role == "admin" or (buyer_id is not None and user.id == buyer_id) or can_work_all_lines(user)


def is_approved(stage: str) -> bool:
    """Send to vendor opens only for a PO with its final approval (an Accounts PO still to be moved to the store counts). A
    list of the allowed stages, so a stage added later never opens it by accident."""
    return stage in RELEASED_STAGES or stage == "approved"


def has_document(po: P2PPurchaseOrder) -> bool:
    return bool(po.document_sharepoint_path)


def terms_editable(po: P2PPurchaseOrder) -> bool:
    """The state half of 'may the terms change now': only while the PO is a draft the buyer works - an Accounts PO waiting for
    the buyer's terms (waiting_on = buyer_terms), or an older PO the buyer himself drafted. Once the PO is submitted (in approval,
    approved, with the vendor, cancelled) they are locked."""
    if po.status != "draft":
        return False
    if po.store_release_required:
        return getattr(po, "waiting_on", None) == "buyer_terms"
    return True


def locked_reason(po: P2PPurchaseOrder, stage: str) -> str | None:
    """Why the terms can't change now (plain words, with what to do), or None while the state allows it."""
    if terms_editable(po):
        return None
    if po.status == "draft":
        if getattr(po, "waiting_on", None) == "accounts_reupload":
            return (f"{po_phrase(po)} was returned because the Tally PO itself is wrong. Accounts upload a corrected Tally PO first; "
                    "the terms pages open for the purchaser again after that.")
        return (f"{po_phrase(po)} is not waiting for its terms pages. They can be changed once Accounts have uploaded the Tally PO "
                "and it waits for the purchaser.")
    return (f"Terms of {po_phrase(po)} are locked - it is {STAGES.get(stage, stage).lower()}. "
            "What the approvers approve is what goes to the vendor.")


def can_send_for_approval(user: User) -> bool:
    """Sending a PO for approval (the buyer's 'Add terms pages' > Save): Edit on Procurement > R.F.Q (the buyers) or Submit on
    Purchase Orders. Admins hold both."""
    return can_perform(user, "p2p", "rfq", "edit") or can_perform(user, "p2p", "purchase_orders", "submit")


NO_SEND_RIGHT = ("Sending a PO for approval needs Edit on Procurement > R.F.Q (buyers) or Submit on Purchase Orders. "
                 "Ask an admin to add one of them to your role (Organization > Role & Permissions).")


def is_po_approver(db: Session, user: User, po: P2PPurchaseOrder) -> bool:
    """True when the user is, or was, an approver (or the one who decided a step) of any approval request of this PO: they may READ
    its terms pages and the PO with its terms - what they sign off on - but never change them."""
    from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep
    from app.modules.p2p.approvals import PO_ENTITY
    return db.query(ApprovalRequestStep.id).join(ApprovalRequest, ApprovalRequest.id == ApprovalRequestStep.request_id).filter(
        ApprovalRequest.entity_type == PO_ENTITY, ApprovalRequest.entity_id == po.id,
        (ApprovalRequestStep.approver_id == user.id) | (ApprovalRequestStep.decided_by_id == user.id)).first() is not None


def sha256_hex(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def freeze_terms(db: Session, po: P2PPurchaseOrder, user: User, tally_sha256: str | None = None, extra: dict | None = None) -> None:
    """The moment a PO is submitted for approval: every field and section as shown is frozen into the PO, with the SHA-256 of the Tally
    PDF the approvers see (when known) and who submitted. Flushes nothing; the caller commits. Later changes to the Tally file are
    detected by `tally_matches` and the approved PO is then never stamped or mailed."""
    cur = terms_for(db, po)
    saved = dict(po.terms_pages or {})
    saved["fields"] = {**cur["fields"], **((extra or {}).get("fields") or {})}
    saved["sections"] = {**cur["sections"], **((extra or {}).get("sections") or {})}
    saved["updated_by"] = user.name or user.email
    saved["updated_at"] = now_iso()
    if tally_sha256:
        saved["tally_sha256"] = tally_sha256
    po.terms_pages = saved
    po.terms_submitted_at = datetime.now(timezone.utc)
    po.terms_submitted_by_id = user.id


def tally_matches(po: P2PPurchaseOrder, tally_bytes: bytes) -> bool:
    """False only when a SHA-256 was frozen at submission and the Tally file now is another one. A PO submitted before the hash was
    kept (none stored) is not blocked."""
    frozen = (getattr(po, "terms_pages", None) or {}).get("tally_sha256")
    return not frozen or frozen == sha256_hex(tally_bytes)


def purchase_head_users(db: Session) -> list[User]:
    """The Purchase heads: active people holding All buyers' lines (edit) - told when a PO waits for terms and has no buyer."""
    return [u for u in db.query(User).filter(User.is_active.is_(True)).order_by(User.name).all()
            if u.role != "admin" and can_work_all_lines(u)]


# ── Values ──────────────────────────────────────────────────────────────────

def _payment_terms_of(db: Session, po: P2PPurchaseOrder) -> str:
    """The payment terms the awarded vendor quoted, else the RFQ's, else blank."""
    from app.modules.p2p.models.rfq import RFQ
    from app.modules.p2p.models.vendor_quotation import VendorQuotation
    if po.vendor_quotation_id:
        vq = db.get(VendorQuotation, po.vendor_quotation_id)
        if vq is not None and (vq.payment_terms or "").strip():
            return vq.payment_terms.strip()
    if po.rfq_id:
        rfq = db.get(RFQ, po.rfq_id)
        if rfq is not None and (rfq.payment_terms or "").strip():
            return rfq.payment_terms.strip()
    return ""


def _delivery_of(db: Session, po: P2PPurchaseOrder) -> str:
    """The delivery period: the buyer's 'Delivery (days after PO)' from Send to Accounts - 'Within N days of the PO date (by
    dd/mm/yyyy)' - else the PO's expected delivery date, else blank."""
    from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
    if po.rfq_id and po.vendor_quotation_id:
        h = (db.query(RFQVendorHandoff)
             .filter(RFQVendorHandoff.rfq_id == po.rfq_id, RFQVendorHandoff.vendor_quotation_id == po.vendor_quotation_id,
                     RFQVendorHandoff.delivery_days.isnot(None))
             .order_by(RFQVendorHandoff.withdrawn_at.isnot(None), RFQVendorHandoff.id.desc()).first())
        if h is not None and po.po_date is not None:
            by = po.po_date + timedelta(days=h.delivery_days)
            return f"Within {h.delivery_days} days of the PO date (by {by.strftime('%d/%m/%Y')})"
    return po.expected_delivery.strftime("%d/%m/%Y") if po.expected_delivery else ""


def terms_for(db: Session, po: P2PPurchaseOrder) -> dict:
    """{"fields": {key: text}, "sections": {key: text}, "saved": bool, "updated_by": str|None, "updated_at": str|None}"""
    saved = po.terms_pages or {}
    fields: dict[str, str] = {}
    for k, _label, _d, _long in PAGE2_FIELDS:
        if k in (saved.get("fields") or {}):
            fields[k] = saved["fields"][k] or ""
        elif k == "payment_terms":
            fields[k] = _payment_terms_of(db, po) or _DEFAULTS[k] or ""
        elif k == "delivery":
            fields[k] = _delivery_of(db, po) or _DEFAULTS[k] or ""
        else:
            fields[k] = _DEFAULTS[k] or ""
    sections = {k: ((saved.get("sections") or {}).get(k) if k in (saved.get("sections") or {}) else _DEFAULTS[k]) or ""
                for k, _h, _d in PAGE3_SECTIONS}
    return {"fields": fields, "sections": sections, "saved": bool(saved.get("fields") or saved.get("sections")),
            "updated_by": saved.get("updated_by"), "updated_at": saved.get("updated_at")}


def clean_payload(fields: dict | None, sections: dict | None) -> tuple[dict, dict]:
    allowed_f = {k for k, *_ in PAGE2_FIELDS}
    allowed_s = {k for k, *_ in PAGE3_SECTIONS}
    f = {k: str(v or "").strip() for k, v in (fields or {}).items() if k in allowed_f}
    s = {k: str(v or "").strip() for k, v in (sections or {}).items() if k in allowed_s}
    too_long = next((k for k, v in {**f, **s}.items() if len(v) > 8000), None)
    if too_long:
        raise HTTPException(status_code=422, detail=f"'{too_long.replace('_', ' ')}' is longer than 8000 characters - shorten it.")
    return f, s


# ── Word -> PDF ─────────────────────────────────────────────────────────────

def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in (text or "").split("\n") if ln.strip()]


def build_docx(po: P2PPurchaseOrder, terms: dict, tally_pages: int = 1, terms_pages: int = 2) -> bytes:
    """The two terms pages in the company's own PO format (owner, 2026-12-02): plain A4 with NO letterhead, one thin black box
    (a page border) around each page's content; first line inside the box in bold - "PO No: <Tally PO number>  Date: <PO date>" and,
    right-aligned, "Page X of Y" (Y = the Tally PO's pages + the terms pages); every field "Label: value" with the label bold and
    underlined (no grid); numbered lists "01." "02." with a hanging indent. The bottom SIGNOFF_BAND_MM of the box is always kept free
    (the page's bottom margin carries it, so every page of the file keeps it): after the final approval the company stamp and the
    approving Director's signature are drawn there (po_signature.terms_signoff_spot) - the pages break at the same place before and
    after the approval. tally_pages / terms_pages feed the "Page X of Y" line."""
    from docx import Document
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt

    from app.modules.p2p.po_signature import BOX_INSET_MM, SIGNOFF_BAND_MM

    side_mm = 18.0
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(side_mm)
    sec.top_margin = Mm(BOX_INSET_MM + 8)
    sec.bottom_margin = Mm(BOX_INSET_MM + SIGNOFF_BAND_MM + 2)
    sec.header_distance = sec.footer_distance = Mm(5)
    # One thin black box per page: a page border, BOX_INSET_MM from the sheet's edge (the border's space is in points).
    borders = OxmlElement("w:pgBorders")
    borders.set(qn("w:offsetFrom"), "page")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:space"), str(min(round(BOX_INSET_MM / 25.4 * 72), 31)))
        b.set(qn("w:color"), "000000")
        borders.append(b)
    sec._sectPr.append(borders)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    normal.font.size = Pt(9)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0

    usable = Mm(210 - 2 * side_mm)
    ref = (po.external_ref or "").strip() or po.po_number
    date_txt = po.po_date.strftime("%d/%m/%Y") if po.po_date else ""
    total = max(int(tally_pages or 1), 1) + max(int(terms_pages or 2), 1)

    def para(after: float = 2, first_page_break: bool = False):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.page_break_before = first_page_break
        return p

    def run(p, text: str, bold: bool = False, underline: bool = False):
        r = p.add_run(text)
        r.bold, r.underline = bold, underline
        return r

    def first_line(x: int, page_break: bool) -> None:
        p = para(after=8, first_page_break=page_break)
        p.paragraph_format.tab_stops.add_tab_stop(usable, WD_TAB_ALIGNMENT.RIGHT)
        run(p, f"PO No: {ref}      Date: {date_txt}", bold=True)
        run(p, f"\tPage {x} of {total}", bold=True)

    def title(text: str) -> None:
        run(para(after=4), text, bold=True, underline=True)

    def blank() -> None:
        para(after=0)

    def labelled(label: str, value: str) -> None:
        """'Label: value' - bold underlined label, the value in normal text on the same line; extra lines under it."""
        lines = (value or "").split("\n")
        p = para()
        run(p, f"{label}:", bold=True, underline=True)
        run(p, f" {lines[0].strip()}" if lines and lines[0].strip() else "")
        for extra in lines[1:]:
            if extra.strip():
                run(para(), extra.strip())

    def numbered(items: list[str]) -> None:
        for i, text in enumerate(items, start=1):
            p = para(after=2)
            p.paragraph_format.left_indent = Mm(9)
            p.paragraph_format.first_line_indent = Mm(-9)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(9))
            run(p, f"{i:02d}.\t{text}")

    def section(key: str) -> None:
        printed, style = SECTION_PRINT[key]
        items = _lines(terms["sections"].get(key, ""))
        if not items:
            return
        if style == "inline":
            p = para(after=4)
            run(p, printed, bold=True, underline=True)
            run(p, " " + " ".join(items))
        else:
            if printed:
                title(printed)
            numbered(items)
            blank()

    labels = {k: label for k, label, _d, _l in PAGE2_FIELDS}
    fields = terms["fields"]

    # ── Page 2: commercial terms ──
    first_line(tally_pages + 1, page_break=False)
    title(PAGE2_TITLE)
    for k in _FIELDS_BEFORE_BLANK:
        labelled(labels[k], fields.get(k, ""))
    blank()
    for k in _FIELDS_AFTER_BLANK:
        labelled(labels[k], fields.get(k, ""))
    docs = _lines(fields.get("documents", ""))
    p = para()
    run(p, "Documents:", bold=True, underline=True)
    run(p, " " + DOCUMENTS_INTRO)
    numbered(docs)
    blank()
    for key in ("test_certificates", "force_majeure", "cancellation", "acceptance"):
        section(key)

    # ── Page 3: general terms ──
    first_line(total, page_break=True)
    title(PAGE3_TITLE)
    section("general_terms")

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def _page_count(pdf: bytes | None) -> int:
    """Pages of a PDF; 0 when it can't be read."""
    if not pdf or b"%PDF" not in pdf[:1024]:
        return 0
    try:
        from pypdf import PdfReader
        return len(PdfReader(io.BytesIO(pdf)).pages)
    except Exception:
        return 0


async def _tally_pages(po: P2PPurchaseOrder) -> int:
    """Pages of the uploaded Tally PO (1 for a file that isn't a readable PDF or can't be fetched): the 'Page X of Y' line counts them."""
    from app.utils.sharepoint import download_file_content
    if not po.document_sharepoint_path:
        return 1
    try:
        data, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, po.document_sharepoint_path)
    except Exception:
        return 1
    return (await run_in_threadpool(_page_count, data)) or 1


# Terms PDFs SharePoint already rendered, keyed by the Word file's content. The same terms give the same PDF, so the preview,
# the download and the vendor mail of one PO convert it once instead of every time (each conversion is an upload plus a
# server-side render: several seconds). Kept in this process only, newest 64.
_TERMS_PDF_CACHE: OrderedDict[str, bytes] = OrderedDict()
_TERMS_PDF_CACHE_MAX = 64
_TERMS_PDF_LOCK = threading.Lock()


def _docx_key(data: bytes) -> str:
    """Fingerprint of a Word file's content. docProps/ is left out: it carries the save time, which differs on every build."""
    h = hashlib.sha256()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in sorted(z.namelist()):
            if name.startswith("docProps/"):
                continue
            h.update(name.encode())
            h.update(b"\0")
            h.update(z.read(name))
            h.update(b"\0")
    return h.hexdigest()


def _cached_terms_pdf(key: str) -> bytes | None:
    with _TERMS_PDF_LOCK:
        pdf = _TERMS_PDF_CACHE.get(key)
        if pdf is not None:
            _TERMS_PDF_CACHE.move_to_end(key)
        return pdf


def _remember_terms_pdf(key: str, pdf: bytes) -> None:
    with _TERMS_PDF_LOCK:
        _TERMS_PDF_CACHE[key] = pdf
        _TERMS_PDF_CACHE.move_to_end(key)
        while len(_TERMS_PDF_CACHE) > _TERMS_PDF_CACHE_MAX:
            _TERMS_PDF_CACHE.popitem(last=False)


async def terms_pdf(db: Session, po: P2PPurchaseOrder, user: User, tally_pages: int | None = None) -> bytes:
    """The terms pages as PDF (SharePoint renders the Word file). The Word file is kept on the PO and overwritten. `tally_pages` = pages of
    the Tally PO when the caller has it (else it is read). If the terms run to more than two pages the file is rebuilt once with the
    real page count in 'Page X of Y'."""
    from app.utils.sharepoint import download_item, replace_item_content, sanitize_folder_name, upload_bytes_to_sharepoint
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) isn't configured on the server - ask IT to set SHAREPOINT_SITE_ID.")
    if tally_pages is None:
        tally_pages = await _tally_pages(po)
    terms = terms_for(db, po)
    ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    item_id = (po.terms_pages or {}).get("docx_item_id")

    async def put(data: bytes) -> None:
        nonlocal item_id
        if item_id:
            try:
                await replace_item_content(settings.SHAREPOINT_SITE_ID, item_id, data, ctype)
                return
            except HTTPException:
                item_id = None  # removed in SharePoint: upload a new one
        # A Tally PO number has slashes (PO/P1/25-26/14/01): one folder per PO, never one folder per slash.
        safe = sanitize_folder_name(po.po_number.replace("/", "-"))
        up = await upload_bytes_to_sharepoint(settings.SHAREPOINT_SITE_ID, f"Procurement-media/po-terms/{safe}", f"{safe} terms.docx", ctype, data)
        item_id = up.get("item_id")
        # The upload above took time: never write back the terms read before it (the buyer may have saved or submitted meanwhile).
        # Re-read the PO locked and set ONLY the Word file's id.
        fresh = db.query(P2PPurchaseOrder).filter(P2PPurchaseOrder.id == po.id).populate_existing().with_for_update().one()
        stored = dict(fresh.terms_pages or {})
        stored["docx_item_id"] = item_id
        fresh.terms_pages = stored
        db.commit()

    # Building the Word file and reading PDFs is CPU work: it runs in a worker thread so other users' requests are not held up.
    docx = await run_in_threadpool(build_docx, po, terms, tally_pages, 2)
    key = await run_in_threadpool(_docx_key, docx)
    cached = _cached_terms_pdf(key)
    if cached is not None:
        return cached
    await put(docx)
    pdf = await download_item(settings.SHAREPOINT_SITE_ID, item_id, as_pdf=True)
    n = await run_in_threadpool(_page_count, pdf)
    if n and n != 2:
        await put(await run_in_threadpool(build_docx, po, terms, tally_pages, n))
        pdf = await download_item(settings.SHAREPOINT_SITE_ID, item_id, as_pdf=True)
    _remember_terms_pdf(key, pdf)
    return pdf


async def final_pdf(db: Session, po: P2PPurchaseOrder, user: User, with_terms: bool = True, tally_bytes: bytes | None = None,
                    strict: bool = False) -> bytes:
    """The ONE builder of the PO file that is opened, downloaded and mailed: the uploaded Tally PO and, behind it, the two terms
    pages. Once the PO has its final approval the company stamp and the approving Director's signature are drawn on every page of
    both (p2p/po_signature.py); before that nothing is added. `tally_bytes` = the stored Tally PO when the caller has read it
    already. `with_terms=False` = the Tally PO alone (a non-PDF upload can't be joined and goes out as it is).

    The Tally file must be the one the approvers saw (SHA-256 frozen at submission): if it changed, nothing is stamped. `strict=True`
    (the vendor mail) refuses with 409 and the reason whenever an approved PO would go out without its complete sign-off - a changed
    Tally file, a missing stamp or Director signature, or a stamping failure. A plain download goes out with what could be drawn
    (logged). The sign-off (database read, stamp image, drawing) and the PDF work run in a worker thread, so other users' requests
    are not held up while a PO file is built."""
    from app.modules.p2p import po_signature
    from app.utils.document_merge import merge_pdf
    from app.utils.sharepoint import download_file_content

    if tally_bytes is None:
        if not has_document(po):
            raise HTTPException(status_code=409, detail=f"{po_phrase(po)} has no uploaded PO file yet. Accounts upload the Tally PO first; then the terms pages can be added.")
        tally_bytes, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, po.document_sharepoint_path or "")
    is_pdf = b"%PDF" in tally_bytes[:1024]
    problems: list[str] = []
    marked = tally_bytes
    if is_pdf:
        marked, problem = await run_in_threadpool(po_signature.sign_checked, db, po, tally_bytes)
        if problem:
            problems.append(problem)
    terms_part = None
    if with_terms and is_pdf:
        pages = (await run_in_threadpool(_page_count, tally_bytes)) or 1
        terms_part, problem = await run_in_threadpool(
            po_signature.sign_checked, db, po, await terms_pdf(db, po, user, tally_pages=pages), terms_pages=True)
        if problem and problem not in problems:
            problems.append(problem)
    if strict and problems:
        raise HTTPException(status_code=409, detail=" ".join(problems))
    if terms_part is None:
        return marked
    return await run_in_threadpool(merge_pdf, marked, terms_part)


async def merged_pdf(db: Session, po: P2PPurchaseOrder, user: User, strict: bool = False) -> bytes:
    """The uploaded Tally PO followed by the two terms pages (final_pdf); 422 when the upload isn't a PDF."""
    from app.utils.sharepoint import download_file_content
    if not has_document(po):
        raise HTTPException(status_code=409, detail=f"{po_phrase(po)} has no uploaded PO file yet. Accounts upload the Tally PO first; then the terms pages can be added.")
    po_bytes, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, po.document_sharepoint_path or "")
    if not po_bytes[:1024].lstrip().startswith(b"%PDF") and b"%PDF" not in po_bytes[:1024]:
        raise HTTPException(status_code=422, detail=(
            f"The uploaded PO file '{po.document_filename}' is not a PDF, so the terms pages can't be joined to it. "
            "Ask Accounts to upload the Tally PO as a PDF."))
    return await final_pdf(db, po, user, True, tally_bytes=po_bytes, strict=strict)


# ── Mail to the vendor ──────────────────────────────────────────────────────

def vendor_emails(db: Session, po: P2PPurchaseOrder) -> tuple[list[str], str]:
    """Every email of the vendor's contact people (main contact first) and the main contact's name."""
    from app.modules.accounts.models.vendor import Vendor
    from app.modules.accounts.services.vendor_contacts import contacts_of
    v = db.get(Vendor, po.vendor_id) if po.vendor_id else None
    if v is None:
        return [], ""
    emails: list[str] = []
    for c in contacts_of(v):
        for e in c.get("emails") or []:
            if e and e.lower() not in {x.lower() for x in emails}:
                emails.append(e)
    main = contacts_of(v)[0]["name"] if contacts_of(v) else ""
    return emails, main


def vendor_contact_list(db: Session, po: P2PPurchaseOrder) -> list[dict]:
    """[{name, email}] - every email of every contact person on the vendor (Procurement > Vendors), for the To picker."""
    from app.modules.accounts.models.vendor import Vendor
    from app.modules.accounts.services.vendor_contacts import contacts_of
    v = db.get(Vendor, po.vendor_id) if po.vendor_id else None
    out: list[dict] = []
    for c in (contacts_of(v) if v is not None else []):
        for e in c.get("emails") or []:
            if e and e.lower() not in {x["email"].lower() for x in out}:
                out.append({"name": c.get("name") or v.name, "email": e})
    return out


def draft_mail(db: Session, po: P2PPurchaseOrder, sender: User) -> dict:
    # The vendor knows the PO by its Tally number (owner, 2026-12-03); the portal number only when there is none.
    tally_no = (po.external_ref or "").strip() or po.po_number
    to, contact = vendor_emails(db, po)
    terms = terms_for(db, po)["fields"]
    lines = [f"Dear {contact or 'Sir / Madam'},", "",
             f"Please find attached our Purchase Order {tally_no} dated {po.po_date.strftime('%d/%m/%Y') if po.po_date else ''}, "
             "with our commercial terms and conditions.", ""]
    if terms.get("delivery"):
        lines.append(f"Delivery: {terms['delivery']}")
    if terms.get("payment_terms"):
        lines.append(f"Payment terms: {terms['payment_terms']}")
    if terms.get("delivery") or terms.get("payment_terms"):
        lines.append("")
    lines += ["Please send the order confirmation within 2 days, and mention this PO number on your invoice and delivery challan.", "",
              "Regards,", sender.name or sender.email, sender.email]
    return {"to": to, "cc": [sender.email] if sender.email else [], "subject": f"Purchase Order {tally_no}",
            "p2p_request_id": po.p2p_request_id, "vendor_contacts": vendor_contact_list(db, po),
            "body": "\n".join(lines), "attachment": f"{file_safe(po)} with terms.pdf",
            # The requisition files of this PO's lines (drawings, specs) go with the PO (owner, 2026-12-03).
            "line_files": [{"id": a.id, "name": a.filename, "size": a.size} for a in po_line_file_rows(db, po)]}


def po_line_file_rows(db: Session, po: P2PPurchaseOrder) -> list:
    """The requisition line files of the lines on this PO."""
    from app.modules.p2p.rfq_mail import line_attachment_rows
    if not po.p2p_request_id:
        return []
    return line_attachment_rows(db, po.p2p_request_id, [it.pr_item_id for it in po.items])


async def send_mail(sender: User, to: list[str], cc: list[str], subject: str, body: str, filename: str, pdf: bytes,
                    extra_files: list[dict] | None = None) -> None:
    """extra_files: [{name, content_type, content_bytes}] sent after the PO PDF (the line files)."""
    from app.auth.microsoft import get_app_graph_token
    html = "<div style=\"font-family:Arial,sans-serif;font-size:14px;line-height:1.5\">" + escape(body).replace("\n", "<br>") + "</div>"
    message = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": html},
        "toRecipients": [{"emailAddress": {"address": a}} for a in to],
        "ccRecipients": [{"emailAddress": {"address": a}} for a in cc],
        "attachments": [{"@odata.type": "#microsoft.graph.fileAttachment", "name": filename, "contentType": "application/pdf",
                         "contentBytes": base64.b64encode(pdf).decode()}]
        + [{"@odata.type": "#microsoft.graph.fileAttachment", "name": f["name"], "contentType": f.get("content_type") or "application/octet-stream",
            "contentBytes": base64.b64encode(f["content_bytes"]).decode()} for f in (extra_files or [])],
    }
    try:
        token = await get_app_graph_token()
        async with httpx.AsyncClient(timeout=120 if extra_files else 60) as client:
            resp = await client.post(f"https://graph.microsoft.com/v1.0/users/{sender.email}/sendMail",
                                     headers={"Authorization": f"Bearer {token}"}, json={"message": message, "saveToSentItems": True})
    except Exception as exc:  # network / token
        raise HTTPException(status_code=502, detail=f"The mail could not be sent: {exc}. Check the connection and try again.") from exc
    if resp.status_code not in (200, 202):
        raise HTTPException(status_code=502, detail=(
            f"Microsoft 365 refused to send the mail from {sender.email} (error {resp.status_code}). "
            "Check that your mailbox is active, or ask IT to check the portal's mail permission."))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
