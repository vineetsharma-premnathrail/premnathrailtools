"""The RFQ email a vendor receives (2026-10-22): what we need, how much, by
when to quote, our late delivery clause and exactly what to put in the reply,
so the buyer can record it as a line quotation. Sent FROM the buyer's own
Microsoft 365 mailbox (never the shared service mailbox), so it sits in their
Sent Items and the vendor's reply lands straight in their inbox."""
from datetime import date
from html import escape

from sqlalchemy.orm import Session

from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.user import User
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_invite import RFQVendorInvite
from app.modules.p2p.po_split import buy_qty_by_pr_item
from app.utils.email import _logo_header, _send_graph_mail

COMPANY = "Premnath Engineering Works"


def _qty(q: float) -> str:
    return f"{q:g}"


def _items_html(pr: P2PRequest, rfq: RFQ) -> str:
    """Only the lines THIS RFQ asks quotes for (one buyer's lines), never the whole requisition."""
    buy = buy_qty_by_pr_item(pr)
    asked = {r.pr_item_id: r.quantity for r in rfq.items if r.withdrawn_at is None}
    for pid in list(buy):
        # What the RFQ was raised for, never more than is still to buy.
        buy[pid] = min(asked.get(pid) or buy[pid], buy[pid])
    rows = []
    for n, i in enumerate([i for i in pr.items if i.id in asked and buy.get(i.id, 0) > 0], start=1):
        make = " / ".join(x for x in (i.make, i.part_code) if x)
        rows.append(
            f'<tr style="background:{"#f8fafc" if n % 2 else "#fff"}">'
            f'<td style="padding:8px 10px;border-top:1px solid #e2e8f0">{n}</td>'
            f'<td style="padding:8px 10px;border-top:1px solid #e2e8f0">{escape(i.item_name)}'
            + (f'<div style="color:#64748b;font-size:12px">{escape(make)}</div>' if make else "")
            + f'</td><td style="padding:8px 10px;border-top:1px solid #e2e8f0;text-align:right;white-space:nowrap">'
              f'{_qty(buy[i.id])} {escape(i.unit or "")}</td></tr>')
    head = ('<tr style="background:#0f172a;color:#fff">'
            '<th style="padding:8px 10px;text-align:left">#</th><th style="padding:8px 10px;text-align:left">Item</th>'
            '<th style="padding:8px 10px;text-align:right">Quantity</th></tr>')
    return f'<table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0">{head}{"".join(rows)}</table>'


def _due(rfq) -> str:
    return rfq.quote_due_date.strftime("%d-%m-%Y") if rfq.quote_due_date else "as soon as possible"


def default_subject(quote_due_date) -> str:
    """The standard subject without the RFQ number (added when the mail goes out)."""
    due = quote_due_date.strftime("%d-%m-%Y") if quote_due_date else "as soon as possible"
    return f"Request for Quotation — {COMPANY} (quote by {due})"


def default_intro(quote_due_date) -> str:
    due = quote_due_date.strftime("%d-%m-%Y") if quote_due_date else "as soon as possible"
    return f"Please send us your best quotation for the items below by {due}."


def mail_subject(rfq, reminder: bool) -> str:
    """The purchaser's subject (RFQ form) or the standard one; the RFQ number is always in it so replies can be traced."""
    base = (rfq.mail_subject or "").strip() or default_subject(rfq.quote_due_date)
    number = rfq.rfq_number or ""
    if number and number not in base:
        base = f"{base} [{number}]"
    return ("Reminder: " if reminder else "") + base


def build_rfq_email(rfq: RFQ, pr: P2PRequest, buyer: User | None, contact_name: str | None, reminder: bool,
                    vendor_terms: str | None = None) -> tuple[str, str]:
    due = _due(rfq)
    subject = mail_subject(rfq, reminder)
    buyer_name = (buyer.name or buyer.email) if buyer else "Purchase Department"
    buyer_line = escape(buyer_name) + (f" · {escape(buyer.email)}" if buyer and buyer.email else "")
    custom = (getattr(rfq, "mail_intro", None) or "").strip()
    intro = (f"This is a reminder for our request for quotation {escape(rfq.rfq_number)}. We have not received your quotation yet — "
             f"please send it by <strong>{due}</strong>." if reminder else
             f'<span style="white-space:pre-wrap">{escape(custom)}</span>' if custom else
             f"Please send us your best quotation for the items below by <strong>{due}</strong>.")
    note = (f'<div style="border-left:4px solid #f97316;background:#fff7ed;padding:12px 14px;margin:0 0 18px;font-size:13px;'
            f'white-space:pre-wrap">{escape(rfq.invite_message)}</div>' if rfq.invite_message else "")
    late = (f'<p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:18px 0 6px">'
            f'Late delivery clause</p><p style="margin:0;font-size:13px;white-space:pre-wrap">{escape(rfq.late_delivery_clause)}</p>'
            if rfq.late_delivery_clause else "")
    # The vendor's own terms & conditions (vendor master) are used on the RFQ only, not on the PO.
    vterms = (f'<p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:18px 0 6px">'
              f'Terms & conditions</p><p style="margin:0;font-size:13px;white-space:pre-wrap">{escape(vendor_terms.strip())}</p>'
              if vendor_terms and vendor_terms.strip() else "")
    body = f"""
    <p style="margin:0 0 10px;font-size:14px;color:#1e293b">Dear {escape(contact_name or "Sir / Madam")},</p>
    <p style="margin:0 0 18px;font-size:14px;color:#475569;line-height:1.6">{intro}</p>
    {note}
    {_items_html(pr, rfq)}
    <p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:18px 0 6px">Please include in your reply</p>
    <ol style="margin:0;padding-left:18px;font-size:13px;color:#1e293b;line-height:1.7">
      <li>Unit rate for each item (and any discount)</li>
      <li>GST % and HSN code</li>
      <li>Delivery time (days from the purchase order)</li>
      <li>Payment terms</li>
      <li>Freight and packing, if charged extra</li>
      <li>Validity of the quotation</li>
      <li>Your quotation as a PDF attachment, quoting <strong>{escape(rfq.rfq_number)}</strong></li>
    </ol>
    {late}
    {vterms}
    <p style="margin:20px 0 0;font-size:14px;color:#1e293b">Regards,<br><strong>{buyer_line}</strong><br>Purchase Department, {COMPANY}</p>"""
    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:660px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="background:#0f172a;padding:18px 28px">
    <p style="color:#94a3b8;font-size:11px;margin:0 0 4px;text-transform:uppercase;letter-spacing:1px">Request for Quotation</p>
    <h2 style="color:#fff;margin:0;font-size:20px;font-weight:700">{escape(rfq.rfq_number)}</h2>
  </div>
  <div style="padding:28px">{body}</div>
  <div style="background:#f8fafc;padding:14px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">Reply to this email — it reaches our purchaser directly.</p>
  </div>
</div></body></html>"""
    return subject, html


# Microsoft Graph sendMail takes the files inside one request (about 4 MB in all after encoding): keep the files under this.
MAX_ATTACH_BYTES = 3 * 1024 * 1024


def line_attachment_rows(db: Session, pr_id: int, pr_item_ids) -> list:
    """The requisition files of these lines (drawings, specs), oldest first."""
    from app.modules.p2p.models.p2p_request_attachment import P2PRequestAttachment

    ids = {i for i in pr_item_ids if i}
    if not ids:
        return []
    return (db.query(P2PRequestAttachment)
            .filter(P2PRequestAttachment.p2p_request_id == pr_id, P2PRequestAttachment.item_id.in_(ids))
            .order_by(P2PRequestAttachment.id).all())


async def line_files(db: Session, rfq: RFQ, pr: P2PRequest) -> tuple[list[dict], list[str]]:
    """The files on the lines this RFQ asks quotes for (owner, 2026-12-03), read once for every vendor's mail."""
    return await read_files(line_attachment_rows(db, pr.id, [r.pr_item_id for r in rfq.items if r.withdrawn_at is None]))


async def read_files(rows: list, budget: int = MAX_ATTACH_BYTES) -> tuple[list[dict], list[str]]:
    """Download these requisition files for a mail. Returns (attachments for _send_graph_mail, names left out because
    the mail would get too big or the file could not be read)."""
    from app.core.config import settings
    from app.utils.sharepoint import download_file_content

    files, skipped, total = [], [], 0
    MAX = budget
    for a in rows:
        if a.size and total + a.size > MAX:
            skipped.append(a.filename)
            continue
        try:
            content, ctype = await download_file_content(settings.SHAREPOINT_SITE_ID, a.sharepoint_path or "")
        except Exception:
            skipped.append(a.filename)
            continue
        if total + len(content) > MAX:
            skipped.append(a.filename)
            continue
        total += len(content)
        files.append({"name": a.filename, "content_type": a.content_type or ctype or "application/octet-stream", "content_bytes": content})
    return files, skipped


def cc_people(db: Session, rfq: RFQ) -> list[tuple[str, str]]:
    """The people picked under CC on the RFQ (rfq_notify_users): put in CC of every vendor's mail (owner, 2026-12-03)."""
    ids = [row.user_id for row in (rfq.notify_users or [])]
    if not ids:
        return []
    return [(u.email, u.name or u.email) for u in db.query(User).filter(User.id.in_(ids), User.is_active.is_(True)).all() if u.email]


async def send_invite(db: Session, rfq: RFQ, pr: P2PRequest, invite: RFQVendorInvite, buyer: User | None,
                      contact_name: str | None, reminder: bool = False, files: list[dict] | None = None,
                      cc: list[tuple[str, str]] | None = None) -> tuple[bool, str]:
    """Emails one vendor, with the line files attached and the RFQ's CC people in CC. Returns (ok, the real reason when not)."""
    if not invite.email:
        return False, (f"{invite.vendor_name} has no email in the vendor master — add it under Procurement › Vendors, "
                       "then use Resend.")
    if buyer is None or not (buyer.email or "").strip():
        return False, ("The RFQ is sent from the purchaser's own mailbox, but this user has no email in the portal — "
                       "add it under Organization › Users, then use Resend.")
    vendor = db.get(Vendor, invite.vendor_id)
    subject, html = build_rfq_email(rfq, pr, buyer, contact_name, reminder, vendor.terms_conditions if vendor else None)
    ok, err = await _send_graph_mail(buyer.email, subject, html, invite.email, invite.vendor_name,
                                     sender_name=buyer.name or buyer.email, extra_attachments=files or None,
                                     cc=[c for c in (cc or []) if c[0].lower() != buyer.email.lower()] or None)
    if not ok and ("403" in err or "ErrorAccessDenied" in err or "404" in err):
        err = (f"Microsoft 365 didn't let the portal send from {buyer.email} ({err}). Ask IT to allow the portal app "
               "to send mail as this mailbox (Graph Mail.Send for the user), then use Resend.")
    return ok, err


def quote_due_default(db: Session) -> date:
    from datetime import timedelta
    from app.modules.p2p.settings import get_setting
    return date.today() + timedelta(days=int(get_setting(db, "rfq_quote_days") or 3))
