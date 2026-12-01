"""PO terms pages (owner, 2026-12-01): the two pages of the company's standard PO (PO STD. 1) - page 2 the commercial
terms (taxes, freight, payment, delivery, warranty, LD ...), page 3 force majeure, cancellation, acceptance and the
general terms - added behind the Tally PO that Accounts upload.

* The template lives in Procurement > Settings (group "PO terms pages"); every PO starts from it, with its own PO
  number, date, delivery date and the RFQ's payment terms filled in.
* The PO's buyer (or the Purchase head / Accounts) can change any field or text for that PO only (stored on
  p2p_purchase_orders.terms_pages).
* "Download PO with terms" = the uploaded Tally PO + these two pages as one PDF. The pages are built as a Word file on
  the letterhead and turned into PDF by SharePoint (same engine as Word Online).
* "Send to vendor" (only once the PO is approved) mails that PDF from the buyer's mailbox after the buyer has seen and,
  if wanted, changed the draft mail.
"""
from __future__ import annotations

import base64
import io
from datetime import datetime, timezone
from html import escape

import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.permission_registry import can_feature, can_perform
from app.core.settings_framework import SettingSpec, get_setting
from app.modules.main.models.user import User
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder

GROUP = "po_terms"
GROUP_LABEL = "PO terms pages (sent with the PO)"

# Page 2 - one field each: (key, label, default, long text?)
PAGE2_FIELDS: list[tuple[str, str, str, bool]] = [
    ("taxes", "Taxes", "As Applicable", False),
    ("pf_charges", "P&F Charges", "Nil", False),
    ("freight", "Freight", "To Pay Basis", False),
    ("transit_insurance", "Transit Insurance", "", False),
    ("payment_terms", "Payment terms", "", True),
    ("delivery", "Delivery period / terms", "", False),
    ("mode_of_despatch", "Mode of Despatch", "By Road", False),
    ("warranty", "Guarantee / Warranty",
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
    ("documents", "Documents (to be provided at the time of delivery)",
     "Original tax invoice.\nOriginal for Buyer copy.\nGuarantee / Warranty Certificates (if any).\nL/R Copy (if any).\n"
     "Test Certificate / Material Test Certificate / Inspection reports must be submitted along with the consignment.\n"
     "Please send 2 (two) copies of invoices for payment purposes viz. \"Original for buyer\" for claiming GST credit and one extra copy for record.\n"
     "Please mention purchase / work order no., item code, description, Qty, Unit, HSN / SAC of the item in the invoice.\n"
     "Unit of measurement in challan / invoice should be strictly as per purchase order / work order.\n"
     "Please provide a signed copy of Proforma invoice mentioning the HSN code.", True),
]

# Page 3 - headed blocks, one clause per line: (key, heading, default)
PAGE3_SECTIONS: list[tuple[str, str, str]] = [
    ("force_majeure", "Force majeure",
     "The delivery period is subject to force majeure conditions which are beyond the buyer's control and shall include war, war like "
     "operation, strike or lockout at the buyer's or at their sub-suppliers works in India, riots, civil commotion, pestilence, epidemic, "
     "earthquake, fire, storm, floods, restraint, embargo on shipping, detention of railways, acts of state, any governmental action "
     "whether of state or central government and such other like acts of god / or state which will affect the manufacture and "
     "processing of the machinery and equipment covered by the specifications of supplies under this order. In case the fulfilment of "
     "the contractual obligations by the seller is hindered or disturbed by a pandemic or the consequences thereof (such as respective "
     "regulative acts of government, limitations with regard to travel, transport and logistics, closing down of manufacturing "
     "facilities, interruptions of manufacturing chains, etc.), the seller is entitled to declare force majeure as provided in this clause."),
    ("cancellation", "Cancellation / termination",
     "The buyer reserves the right to cancel / terminate this purchase order or any part thereof without assigning any reasons or becoming "
     "liable in any way in such cancellation by giving prior notice to the seller.\n"
     "The buyer shall be entitled to rescind the agreement wholly or in part by a written notice to the seller, if they fail to comply "
     "with the terms of the purchase order or the seller fails to deliver the goods on time and / or replace the rejected goods promptly.\n"
     "The buyer has full liberty to short close the order with prior intimation to the seller by email and / or registered post."),
    ("acceptance", "Acceptance of order",
     "This order expressly becomes a binding contract of the terms set herein when it is accepted by the seller. The seller shall sign and "
     "return the acceptance copy of the order within 3-7 days of receipt of this purchase order. This order will be considered accepted "
     "by you unconditionally, if not acknowledged within 7 days from the date of order."),
    ("general_terms", "General terms",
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

# Filled from the PO itself when the PO has no saved terms yet.
_FROM_PO = {"payment_terms", "delivery"}


def setting_specs() -> list[SettingSpec]:
    """Procurement > Settings: the template of the two pages (one setting per field / block)."""
    out = [SettingSpec(f"po_terms_{k}", GROUP, label, "longtext" if long else "text", default,
                       help=("Filled per PO from the RFQ / PO; this text is used only when the PO has none." if k in _FROM_PO
                             else "Default for every new PO. The buyer can change it on each PO."))
           for k, label, default, long in PAGE2_FIELDS]
    out += [SettingSpec(f"po_terms_{k}", GROUP, f"Page 3 - {heading}", "longtext", default,
                        help="One clause per line. The buyer can change it on each PO.")
            for k, heading, default in PAGE3_SECTIONS]
    return out


# ── Who may do what ─────────────────────────────────────────────────────────

_NOT_YET_APPROVED = ("draft", "in_approval", "rejected", "returned", "cancelled", "approved_pending")


def po_buyer_id(db: Session, po: P2PPurchaseOrder) -> int | None:
    from app.modules.p2p.models.rfq import RFQ
    if po.rfq_id:
        row = db.query(RFQ.buyer_id, RFQ.created_by_id).filter(RFQ.id == po.rfq_id).first()
        if row is not None and (row[0] or row[1]):
            return row[0] or row[1]
    return po.created_by_id


def may_edit(user: User, po: P2PPurchaseOrder, buyer_id: int | None) -> bool:
    """The PO's buyer, the Purchase head, Accounts (Create / Edit on Purchase Orders) or an admin."""
    return (user.role == "admin" or user.id == buyer_id
            or can_feature(user, "p2p", "purchase_requisitions", "all_lines", "edit")
            or can_perform(user, "p2p", "purchase_orders", "create") or can_perform(user, "p2p", "purchase_orders", "edit"))


def is_approved(stage: str) -> bool:
    return stage not in _NOT_YET_APPROVED


def has_document(po: P2PPurchaseOrder) -> bool:
    return bool(po.document_sharepoint_path)


# ── Values ──────────────────────────────────────────────────────────────────

def _payment_terms_of(db: Session, po: P2PPurchaseOrder) -> str:
    from app.modules.p2p.models.rfq import RFQ
    if po.rfq_id:
        rfq = db.get(RFQ, po.rfq_id)
        if rfq is not None and rfq.payment_terms:
            return rfq.payment_terms
    return ""


def terms_for(db: Session, po: P2PPurchaseOrder) -> dict:
    """{"fields": {key: text}, "sections": {key: text}, "saved": bool, "updated_by": str|None, "updated_at": str|None}"""
    saved = po.terms_pages or {}
    fields: dict[str, str] = {}
    for k, _label, _d, _long in PAGE2_FIELDS:
        if k in (saved.get("fields") or {}):
            fields[k] = saved["fields"][k] or ""
        elif k == "payment_terms":
            fields[k] = _payment_terms_of(db, po) or get_setting(db, "p2p", f"po_terms_{k}") or ""
        elif k == "delivery":
            fields[k] = po.expected_delivery.strftime("%d/%m/%Y") if po.expected_delivery else (get_setting(db, "p2p", f"po_terms_{k}") or "")
        else:
            fields[k] = get_setting(db, "p2p", f"po_terms_{k}") or ""
    sections = {k: ((saved.get("sections") or {}).get(k) if k in (saved.get("sections") or {}) else get_setting(db, "p2p", f"po_terms_{k}")) or ""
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

def build_docx(po: P2PPurchaseOrder, terms: dict) -> bytes:
    from docx.enum.text import WD_BREAK
    from app.utils.docx_letterhead import ACCENT, MUTED, cell_margins, new_letterhead_document, set_widths, write

    doc = new_letterhead_document()
    head = f"PO No: {po.po_number}        Date: {po.po_date.strftime('%d/%m/%Y') if po.po_date else ''}"
    write(doc, head, size=9, bold=True, color=MUTED, after=6)
    write(doc, "Commercial Terms and Conditions", size=12, bold=True, color=ACCENT, after=6)
    labels = {k: label for k, label, _d, _l in PAGE2_FIELDS}
    rows = [(labels[k], v) for k, v in terms["fields"].items() if v]
    if rows:
        table = doc.add_table(rows=0, cols=2)
        table.style = "Table Grid"
        cell_margins(table)
        for label, value in rows:
            cells = table.add_row().cells
            write(cells[0], label, bold=True, first=True)
            lines = value.split("\n")
            write(cells[1], lines[0], first=True)
            for extra in lines[1:]:
                write(cells[1], extra)
        set_widths(table, [1.8, 5.2])
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    write(doc, head, size=9, bold=True, color=MUTED, after=6)
    heads = {k: h for k, h, _d in PAGE3_SECTIONS}
    for k, text in terms["sections"].items():
        if not text:
            continue
        write(doc, heads[k], size=10, bold=True, color=ACCENT, after=2)
        lines = [ln for ln in text.split("\n") if ln.strip()]
        for i, ln in enumerate(lines, start=1):
            write(doc, f"{i}. {ln}" if len(lines) > 1 else ln, after=2)
        write(doc, "", after=4)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


async def terms_pdf(db: Session, po: P2PPurchaseOrder, user: User) -> bytes:
    """The two pages as PDF (SharePoint renders the Word file). The Word file is kept on the PO and overwritten."""
    from app.utils.sharepoint import download_item, replace_item_content, sanitize_folder_name, upload_bytes_to_sharepoint
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="File storage (SharePoint) isn't configured on the server - ask IT to set SHAREPOINT_SITE_ID.")
    data = build_docx(po, terms_for(db, po))
    ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    saved = dict(po.terms_pages or {})
    item_id = saved.get("docx_item_id")
    if item_id:
        try:
            await replace_item_content(settings.SHAREPOINT_SITE_ID, item_id, data, ctype)
        except HTTPException:
            item_id = None  # removed in SharePoint: upload a new one
    if not item_id:
        # A Tally PO number has slashes (PO/P1/25-26/14/01): one folder per PO, never one folder per slash.
        safe = sanitize_folder_name(po.po_number.replace("/", "-"))
        up = await upload_bytes_to_sharepoint(settings.SHAREPOINT_SITE_ID, f"Procurement-media/po-terms/{safe}", f"{safe} terms.docx", ctype, data)
        item_id = up.get("item_id")
        saved["docx_item_id"] = item_id
        po.terms_pages = saved
        db.commit()
    return await download_item(settings.SHAREPOINT_SITE_ID, item_id, as_pdf=True)


async def merged_pdf(db: Session, po: P2PPurchaseOrder, user: User) -> bytes:
    """The uploaded Tally PO followed by the two terms pages."""
    from app.utils.document_merge import merge_pdf
    from app.utils.sharepoint import download_file_content
    if not has_document(po):
        raise HTTPException(status_code=409, detail=f"PO {po.po_number} has no uploaded PO file yet. Accounts upload the Tally PO first; then the terms pages can be added.")
    po_bytes, _ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, po.document_sharepoint_path or "")
    if not po_bytes[:1024].lstrip().startswith(b"%PDF") and b"%PDF" not in po_bytes[:1024]:
        raise HTTPException(status_code=422, detail=(
            f"The uploaded PO file '{po.document_filename}' is not a PDF, so the terms pages can't be joined to it. "
            "Ask Accounts to upload the Tally PO as a PDF."))
    return merge_pdf(po_bytes, await terms_pdf(db, po, user))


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


def draft_mail(db: Session, po: P2PPurchaseOrder, sender: User) -> dict:
    to, contact = vendor_emails(db, po)
    terms = terms_for(db, po)["fields"]
    lines = [f"Dear {contact or 'Sir / Madam'},", "",
             f"Please find attached our Purchase Order {po.po_number} dated {po.po_date.strftime('%d/%m/%Y') if po.po_date else ''}, "
             "with our commercial terms and conditions.", ""]
    if terms.get("delivery"):
        lines.append(f"Delivery: {terms['delivery']}")
    if terms.get("payment_terms"):
        lines.append(f"Payment terms: {terms['payment_terms']}")
    if terms.get("delivery") or terms.get("payment_terms"):
        lines.append("")
    lines += ["Please send the order confirmation within 2 days, and mention this PO number on your invoice and delivery challan.", "",
              "Regards,", sender.name or sender.email, sender.email]
    return {"to": to, "cc": [sender.email] if sender.email else [], "subject": f"Purchase Order {po.po_number}",
            "body": "\n".join(lines), "attachment": f"{po.po_number} with terms.pdf".replace("/", "-")}


async def send_mail(sender: User, to: list[str], cc: list[str], subject: str, body: str, filename: str, pdf: bytes) -> None:
    from app.auth.microsoft import get_app_graph_token
    html = "<div style=\"font-family:Arial,sans-serif;font-size:14px;line-height:1.5\">" + escape(body).replace("\n", "<br>") + "</div>"
    message = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": html},
        "toRecipients": [{"emailAddress": {"address": a}} for a in to],
        "ccRecipients": [{"emailAddress": {"address": a}} for a in cc],
        "attachments": [{"@odata.type": "#microsoft.graph.fileAttachment", "name": filename, "contentType": "application/pdf",
                         "contentBytes": base64.b64encode(pdf).decode()}],
    }
    try:
        token = await get_app_graph_token()
        async with httpx.AsyncClient(timeout=60) as client:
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
