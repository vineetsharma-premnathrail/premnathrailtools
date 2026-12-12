"""Service Request email notifications, sent via Microsoft Graph `sendMail`
using the app-only token (no per-user delegated token involved).

The logo is sent as a CID inline attachment (not a remote <img src> URL) so it
renders regardless of the recipient's "block external images" setting — the
previous absolute-URL approach also depended on APP_BASE_URL being publicly
reachable, which it isn't in local dev (it's localhost).
"""
import base64
import logging
import datetime as _dt
from html import escape
from pathlib import Path
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.priority import priority_label
from app.auth.microsoft import get_app_graph_token
from app.modules.main.models.audit_log import AuditLog

logger = logging.getLogger(__name__)

_LOGO_CONTENT_ID = "premnathrail-logo"
_LOGO_PATH = Path(__file__).resolve().parent.parent / "static" / "logo.png"
_logo_b64_cache: str | None = None


def _logo_base64() -> str | None:
    global _logo_b64_cache
    if _logo_b64_cache is None:
        try:
            _logo_b64_cache = base64.b64encode(_LOGO_PATH.read_bytes()).decode("ascii")
        except OSError:
            logger.warning("Could not read logo file at %s; emails will send without it.", _LOGO_PATH)
            _logo_b64_cache = ""
    return _logo_b64_cache or None


def _logo_header() -> str:
    return f'<img src="cid:{_LOGO_CONTENT_ID}" alt="Premnathrail Rail" height="32" style="display:block;height:32px;width:auto">'


# ── Which mailbox a mail goes out from (owner, 2026-12-12) ───────────────────
# The shared service mailbox (SENDER_EMAIL) is for the Service module only. Every other mail goes out
# from the mailbox of the person whose action caused it (it lands in their Sent Items). A mail nobody
# caused (a scheduled reminder / escalation job) is not emailed outside the Service module: the bell and
# Teams still carry it. A sender without a usable mailbox -> that mail is skipped and the log says why.
SERVICE_MAIL_MODULES = frozenset({"erp"})  # "Service Module" (permission key erp)
SERVICE_SENDER_NAME = "Premnathrail Service Team"


def mail_from(module: str | None, db: Session | None = None, *, why: str = "") -> tuple[str, str] | None:
    """(address, display name) to send a `module` mail from, or None = do not email.
    Call it while the request that caused the mail is running (when the mail is queued): the acting
    user is read from the request context, which a background thread or job does not have."""
    if module in SERVICE_MAIL_MODULES:
        if not settings.SENDER_EMAIL:
            logger.warning("Service mail%s not sent: SENDER_EMAIL is not set in the backend .env.", f" ({why})" if why else "")
            return None
        return settings.SENDER_EMAIL, SERVICE_SENDER_NAME
    from app.core.audit_context import get_current_user_id
    from app.modules.main.models.user import User

    uid = get_current_user_id()
    if not uid:
        logger.info("Mail%s not sent: no user caused it (scheduled job) and only the Service module uses the "
                    "service mailbox; the bell / Teams notification still goes out.", f" ({why})" if why else "")
        return None
    own = db is None
    if own:
        from app.db.session import SessionLocal
        db = SessionLocal()
    try:
        user = db.get(User, uid)
        if user is None or not user.is_active or not user.email:
            logger.warning("Mail%s not sent: the user who caused it (id %s) has no active account with an email address.",
                           f" ({why})" if why else "", uid)
            return None
        return user.email, user.name or user.email
    finally:
        if own:
            db.close()


def _write_audit(db: Session, entity_id: int, action: str, performed_by_id: int | None, summary: str | None = None):
    db.add(AuditLog(entity_type="service_request", entity_id=entity_id, action=action, performed_by_id=performed_by_id, summary=summary))


async def _send_graph_mail(
    sender_email: str, subject: str, html_body: str, to_email: str, to_name: str,
    extra_attachments: list[dict] | None = None,
    sender_name: str = "Premnathrail Service Team",
    reply_to: list[tuple[str, str]] | None = None,
    cc: list[tuple[str, str]] | None = None,
) -> tuple[bool, str]:
    """extra_attachments: list of {"name": str, "content_type": str, "content_bytes": bytes} —
    sent as regular (non-inline) downloadable file attachments, e.g. a generated report.
    cc: [(email, name)] put in CC of the same mail (e.g. the people copied on an RFQ)."""
    try:
        token = await get_app_graph_token()
    except Exception as exc:
        return False, f"Graph token error: {exc}"

    message: dict[str, object] = {
        "subject": subject,
        "from": {"emailAddress": {"name": sender_name, "address": sender_email}},
        "body": {"contentType": "HTML", "content": html_body},
        "toRecipients": [{"emailAddress": {"name": to_name, "address": to_email}}],
    }
    if reply_to:
        # Replies go to these people (e.g. the buyer), not the shared sender mailbox.
        message["replyTo"] = [{"emailAddress": {"name": n, "address": a}} for a, n in reply_to if a]
    if cc:
        message["ccRecipients"] = [{"emailAddress": {"name": n, "address": a}} for a, n in cc if a]
    attachments: list[dict] = []
    logo_b64 = _logo_base64()
    if logo_b64:
        attachments.append({
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": "logo.png",
            "contentType": "image/png",
            "contentBytes": logo_b64,
            "isInline": True,
            "contentId": _LOGO_CONTENT_ID,
        })
    for att in extra_attachments or []:
        attachments.append({
            "@odata.type": "#microsoft.graph.fileAttachment",
            "name": att["name"],
            "contentType": att.get("content_type", "application/octet-stream"),
            "contentBytes": base64.b64encode(att["content_bytes"]).decode("ascii"),
        })
    if attachments:
        message["attachments"] = attachments
    payload = {"message": message, "saveToSentItems": True}
    try:
        # Files make the request bigger: give it longer than a plain mail.
        async with httpx.AsyncClient(timeout=90 if extra_attachments else 20) as client:
            resp = await client.post(
                f"https://graph.microsoft.com/v1.0/users/{sender_email}/sendMail",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json=payload,
            )
        if resp.status_code in (200, 202):
            return True, ""
        return False, f"Graph error {resp.status_code}: {resp.text[:300]}"
    except Exception as exc:
        return False, f"Request error: {exc}"


def _sr_email_table_row(label: str, value: str, shaded: bool) -> str:
    """`value` (and `label`, defensively) routinely carries free-text fields a
    non-admin user entered (vendor name, remarks, item names, ...) — escape
    both before splicing into the HTML body so that text can never be
    interpreted as markup/links in the recipient's mail client."""
    bg = "background:#f8fafc;" if shaded else ""
    return f'<tr style="{bg}"><td style="padding:10px 14px;color:#64748b;width:180px">{escape(label)}</td><td style="padding:10px 14px;font-weight:700">{escape(value)}</td></tr>'


def _wrap_email_html(body_content: str) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:640px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="padding:32px 28px">{body_content}</div>
  <div style="background:#f8fafc;padding:16px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">This email was auto-generated by Premnathrail ERP Portal. Please do not reply directly to this email.</p>
  </div>
</div>
</body></html>"""


async def send_client_sr_email(db: Session, sr, project, actor_id: int, actor_name: str, event_type: str) -> bool:
    """Send the client-facing "created"/"closed" notification for a Service Request."""
    client_email = sr.reported_by_email
    sender_email = settings.SENDER_EMAIL
    if not client_email or not sender_email:
        return False

    # Typed by portal users and sent to the customer from the company mailbox —
    # escape it so it can't inject markup or links into that email.
    client_name = escape(sr.reported_by_name or (project.client_company if project else None) or "Valued Customer")

    if event_type == "created":
        subject = f"Service Request Registered — {sr.request_number}"
        date_val = sr.created_at.strftime("%d %b %Y") if sr.created_at else _dt.date.today().strftime("%d %b %Y")
        body_content = f"""
    <p style="margin:0 0 16px">Dear <strong>{client_name}</strong>,</p>
    <p style="margin:0 0 20px;line-height:1.7">We would like to inform you that work on your requested service has officially started.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:24px">
      {_sr_email_table_row("Service Request ID", sr.request_number, True)}
      {_sr_email_table_row("Service", sr.issue_title or "—", False)}
      {_sr_email_table_row("Start Date", date_val, True)}
    </table>
    <p style="margin:0 0 28px;line-height:1.7">Our team is currently working on the requested requirements. We will keep you informed of any updates.</p>
    <p style="margin:0">Regards,<br><strong>Premnathrail Service Team</strong></p>"""
    else:
        subject = f"Service Request Completed — {sr.request_number}"
        date_val = _dt.date.today().strftime("%d %b %Y")
        body_content = f"""
    <p style="margin:0 0 16px">Dear <strong>{client_name}</strong>,</p>
    <p style="margin:0 0 20px;line-height:1.7">We are pleased to inform you that the requested service has been completed.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:24px">
      {_sr_email_table_row("Service Request ID", sr.request_number, True)}
      {_sr_email_table_row("Service", sr.issue_title or "—", False)}
      {_sr_email_table_row("Completion Date", date_val, True)}
    </table>
    <p style="margin:0 0 28px;line-height:1.7">Thank you for choosing our services.</p>
    <p style="margin:0">Regards,<br><strong>Premnathrail Service Team</strong></p>"""

    success, error_detail = await _send_graph_mail(sender_email, subject, _wrap_email_html(body_content), client_email, client_name)
    summary = (
        f"Client email ({event_type}) sent to {client_email}."
        if success
        else f"Client email ({event_type}) to {client_email} failed. {error_detail}"
    )
    _write_audit(db, sr.id, "email_sent" if success else "email_failed", actor_id, summary)
    return success


async def send_team_sr_notification(db: Session, sr, project, actor_id: int, actor_name: str, event_type: str = "created") -> None:
    """Send the internal team notification (to TEAM_EMAIL) for a Service Request."""
    team_email = settings.TEAM_EMAIL
    sender_email = settings.SENDER_EMAIL
    if not team_email or not sender_email:
        return

    proj_name = f"{project.serial_number} — {project.model_name}" if project else f"Project #{sr.project_id}"
    client_company = (project.client_company if project else None) or "—"
    priority_colors = {"urgent": "#dc2626", "standard": "#2563eb"}
    priority_color = priority_colors.get((sr.priority or "standard").lower(), "#64748b")
    assigned = sr.assigned_to_name or "—"
    exp_attend = sr.expected_date_to_attend.strftime("%d %b %Y") if sr.expected_date_to_attend else "—"

    if event_type == "created":
        subject = f"[New SR] {sr.request_number} — {sr.issue_title or 'Service Request'}"
        header_label, header_bg = "New Service Request Assigned", "#0f172a"
        start_date = sr.created_at.strftime("%d %b %Y") if sr.created_at else _dt.date.today().strftime("%d %b %Y")
        body_content = f"""
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">A new service request has been assigned and work has been initiated.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row("Service Request ID", sr.request_number, True)}
      {_sr_email_table_row("Client", client_company, False)}
      {_sr_email_table_row("Service", sr.issue_title or "—", True)}
      {_sr_email_table_row("Start Date", start_date, False)}
      {_sr_email_table_row("Machine / Asset", proj_name, True)}
      {_sr_email_table_row("Expected Attend", exp_attend, False)}
      {_sr_email_table_row("Assigned To", assigned, True)}
    </table>
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail Engineering Works</strong></p>"""
    else:
        subject = f"[SR Closed] {sr.request_number} — {sr.issue_title or 'Service Request'}"
        header_label, header_bg = "Service Request Completed", "#064e3b"
        completion_date = _dt.date.today().strftime("%d %b %Y")
        body_content = f"""
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">The following service request has been successfully completed.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row("Service Request ID", sr.request_number, True)}
      {_sr_email_table_row("Client", client_company, False)}
      {_sr_email_table_row("Service", sr.issue_title or "—", True)}
      {_sr_email_table_row("Completion Date", completion_date, False)}
      {_sr_email_table_row("Machine / Asset", proj_name, True)}
    </table>
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail Engineering Works</strong></p>"""

    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:660px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="background:{header_bg};padding:18px 28px;display:flex;align-items:center;justify-content:space-between">
    <div>
      <p style="color:#94a3b8;font-size:11px;margin:0 0 4px;text-transform:uppercase;letter-spacing:1px">{header_label}</p>
      <h2 style="color:#fff;margin:0;font-size:20px;font-weight:700">{sr.request_number}</h2>
    </div>
    <span style="background:{priority_color};color:#fff;font-size:11px;font-weight:700;padding:4px 12px;border-radius:20px;text-transform:uppercase">{(sr.priority or 'standard').upper()}</span>
  </div>
  <div style="padding:28px">{body_content}</div>
  <div style="background:#f8fafc;padding:14px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">This is an automated internal notification from Premnathrail ERP Portal.</p>
  </div>
</div>
</body></html>"""

    success, error = await _send_graph_mail(sender_email, subject, html, team_email, "Service Team")
    if success:
        _write_audit(db, sr.id, "email_sent", actor_id, f"Team notification ({event_type}) sent to {team_email}.")
    else:
        logger.warning("Team SR notification failed: %s", error)
        _write_audit(db, sr.id, "email_failed", actor_id, f"Team notification ({event_type}) to {team_email} failed. {error}")


async def send_purchase_requisition_email(db: Session, pr, sr, project, materials, recipient_emails: list[str]) -> bool:
    """Best-effort notification to the Purchase department when a P2P request is
    raised from a Service Request's Materials tab. `pr` is a P2PRequest (uses
    `.p2p_number`/`.requested_by_id`). Failure is logged and recorded in
    the SR's audit trail but never raised — the request itself is already saved by
    the time this runs (called from a BackgroundTask).

    Styled to match `send_team_sr_notification`'s internal-notification look
    (dark title bar + status badge, info table, boxed callout section) so
    Purchase gets the same visual language as the rest of the team emails."""
    sender_email = settings.SENDER_EMAIL
    if not sender_email or not recipient_emails:
        return False

    from app.modules.main.models.user import User
    raised_by = db.query(User).filter(User.id == pr.requested_by_id).first() if pr.requested_by_id else None
    raised_by_name = (raised_by.name or raised_by.email) if raised_by else "—"
    raised_date = pr.created_at.strftime("%d %b %Y") if pr.created_at else _dt.date.today().strftime("%d %b %Y")

    proj_name = f"{project.serial_number} — {project.model_name}" if project and project.model_name else (project.serial_number if project else f"Project #{sr.project_id}")
    client_name = project.client_company if project else "—"
    site_name = project.site_name if project else "—"

    materials_html = "".join(
        f'<p style="margin:0 0 8px;font-size:13.5px;color:#1e293b">{escape(str(m.material_name or ""))}'
        f'<span style="color:#64748b"> — Qty: {escape(str(m.quantity))} {escape(str(m.unit or ""))}</span></p>'
        for m in materials
    ) if materials else '<p style="margin:0;font-size:13.5px;color:#94a3b8">No materials listed.</p>'

    subject = f"New Purchase Requisition — {pr.p2p_number} (SR {sr.request_number})"
    body_content = f"""
    <p style="margin:0 0 4px;font-size:14px;color:#1e293b;font-weight:700">Dear Purchase Team,</p>
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">A new purchase requisition has been raised from a Service Request's Materials list and is awaiting your review.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row("Purchase Requisition", pr.p2p_number, True)}
      {_sr_email_table_row("Service Request", sr.request_number, False)}
      {_sr_email_table_row("Client", client_name, True)}
      {_sr_email_table_row("Machine / Asset", proj_name, False)}
      {_sr_email_table_row("Site", site_name, True)}
      {_sr_email_table_row("Raised By", raised_by_name, False)}
      {_sr_email_table_row("Raised Date", raised_date, True)}
    </table>
    <p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:0 0 8px">Materials</p>
    <div style="border-left:4px solid #f97316;background:#f8fafc;padding:14px 16px;border-radius:0 8px 8px 0;margin-bottom:20px">
      {materials_html}
    </div>
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail Engineering Works</strong></p>"""

    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:660px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="background:#0f172a;padding:18px 28px;display:flex;align-items:center;justify-content:space-between">
    <div>
      <p style="color:#94a3b8;font-size:11px;margin:0 0 4px;text-transform:uppercase;letter-spacing:1px">New Purchase Requisition Raised</p>
      <h2 style="color:#fff;margin:0;font-size:20px;font-weight:700">{pr.p2p_number}</h2>
    </div>
    <span style="background:#3b82f6;color:#fff;font-size:11px;font-weight:700;padding:4px 12px;border-radius:20px;text-transform:uppercase">Submitted</span>
  </div>
  <div style="padding:28px">{body_content}</div>
  <div style="background:#f8fafc;padding:14px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">This is an automated internal notification from Premnathrail ERP Portal.</p>
  </div>
</div>
</body></html>"""

    any_success = False
    errors = []
    for email in recipient_emails:
        success, error = await _send_graph_mail(sender_email, subject, html, email, "Purchase Team")
        if success:
            any_success = True
        else:
            errors.append(f"{email}: {error}")

    if any_success:
        _write_audit(db, sr.id, "email_sent", None, f"Purchase requisition email ({pr.p2p_number}) sent to {', '.join(recipient_emails)}.")
    else:
        logger.warning("Purchase requisition email failed: %s", "; ".join(errors))
        _write_audit(db, sr.id, "email_failed", None, f"Purchase requisition email ({pr.p2p_number}) failed. {'; '.join(errors)}")
    return any_success


def _p2p_items_table_html(items) -> str:
    if not items:
        return '<p style="margin:0;font-size:13.5px;color:#94a3b8">No items listed.</p>'
    rows = "".join(
        f'<tr><td style="padding:8px 10px;border-bottom:1px solid #e2e8f0">{escape(i.item_name)}</td>'
        f'<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0">{escape(i.make) if i.make else "—"}</td>'
        f'<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0">{escape(i.part_code) if i.part_code else "—"}</td>'
        f'<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;text-align:right">{i.quantity:g} {escape(i.unit) if i.unit else ""}</td>'
        for i in items
    )
    return f"""<table style="width:100%;border-collapse:collapse;font-size:12.5px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      <thead><tr style="background:#f8fafc">
        <th style="padding:8px 10px;text-align:left;color:#64748b">Item</th>
        <th style="padding:8px 10px;text-align:left;color:#64748b">Make</th>
        <th style="padding:8px 10px;text-align:left;color:#64748b">Part Code</th>
        <th style="padding:8px 10px;text-align:right;color:#64748b">Qty</th>
      </tr></thead>
      <tbody>{rows}</tbody>
    </table>"""


def _p2p_email_shell(header_label: str, title: str, badge_label: str, badge_color: str, body_content: str) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:660px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="background:#0f172a;padding:18px 28px;display:flex;align-items:center;justify-content:space-between">
    <div>
      <p style="color:#94a3b8;font-size:11px;margin:0 0 4px;text-transform:uppercase;letter-spacing:1px">{header_label}</p>
      <h2 style="color:#fff;margin:0;font-size:20px;font-weight:700">{title}</h2>
    </div>
    <span style="background:{badge_color};color:#fff;font-size:11px;font-weight:700;padding:4px 12px;border-radius:20px;text-transform:uppercase">{badge_label}</span>
  </div>
  <div style="padding:28px">{body_content}</div>
  <div style="background:#f8fafc;padding:14px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">This is an automated internal notification from Premnathrail ERP Portal.</p>
  </div>
</div>
</body></html>"""


async def send_p2p_pr_approval_email(db: Session, pr, approver, role_label: str, sender: tuple[str, str] | None = None) -> bool:
    """Emails a PR's assigned approver (Department/Project/Plant Head) that a
    P2P request is awaiting their sign-off, with the full PR + line-item
    detail inline so they can review without opening the portal. Called from
    a BackgroundTask right after the PR is created — best-effort, failure is
    logged to the PR's own audit trail but never raised."""
    # From the person who sent it for approval (utils.email.mail_from, decided in the request); None = no email.
    if not sender or not approver or not approver.email:
        return False
    sender_email, sender_name = sender

    from app.modules.main.models.user import User
    from app.modules.p2p.models.p2p_request import P2P_CATEGORIES
    requester = db.query(User).filter(User.id == pr.requested_by_id).first() if pr.requested_by_id else None
    requester_name = (requester.name or requester.email) if requester else "—"
    request_date = pr.request_date.strftime("%d %b %Y") if pr.request_date else "—"
    required_date = pr.required_date.strftime("%d %b %Y") if pr.required_date else "—"

    subject = f"PR Approval Required — {pr.p2p_number}"
    body_content = f"""
    <p style="margin:0 0 4px;font-size:14px;color:#1e293b;font-weight:700">Dear {approver.name or approver.email},</p>
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">A purchase requisition is awaiting your approval as <strong>{role_label}</strong>.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row("PR Number", pr.p2p_number, True)}
      {_sr_email_table_row("Category", P2P_CATEGORIES.get(pr.category_code, pr.category_code), False)}
      {_sr_email_table_row("Department", pr.department or "—", True)}
      {_sr_email_table_row("Requested By", requester_name, False)}
      {_sr_email_table_row("Request Date", request_date, True)}
      {_sr_email_table_row("Required Date", required_date, False)}
      {_sr_email_table_row("Priority", priority_label(pr.priority), True)}
      {_sr_email_table_row("Project / Machine", pr.project_label or "—", False)}
      {_sr_email_table_row("Requirement Type", pr.requirement_type or "—", True)}
      {_sr_email_table_row("Remarks", pr.remarks or "—", False)}
    </table>
    <p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:0 0 8px">Items</p>
    {_p2p_items_table_html(pr.items)}
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail ERP Portal</strong></p>"""
    html = _p2p_email_shell("Purchase Requisition — Approval Required", pr.p2p_number, "Pending Approval", "#f97316", body_content)

    success, error = await _send_graph_mail(sender_email, subject, html, approver.email, approver.name or approver.email, sender_name=sender_name)
    summary = (
        f"PR approval email ({role_label}) sent to {approver.email}."
        if success else f"PR approval email ({role_label}) to {approver.email} failed. {error}"
    )
    db.add(AuditLog(
        entity_type="p2p_request", entity_id=pr.id,
        action="email_sent" if success else "email_failed", performed_by_id=None, summary=summary,
    ))
    if not success:
        logger.warning("PR approval email failed: %s", error)
    return success


async def send_p2p_po_approval_email(db: Session, pr, po, approver, role_label: str, sender: tuple[str, str] | None = None) -> bool:
    """Emails a PO approver (Purchase Head / Director / Partner) that a purchase
    order raised against a PR is awaiting their sign-off, with the full PO +
    line-item detail inline. Called from a BackgroundTask right after the PO
    is raised — best-effort, failure is logged to the PR's audit trail but
    never raised."""
    # From the person who sent it for approval (utils.email.mail_from, decided in the request); None = no email.
    if not sender or not approver or not approver.email:
        return False
    sender_email, sender_name = sender

    from app.modules.main.models.user import User
    creator = db.query(User).filter(User.id == po.created_by_id).first() if po.created_by_id else None
    creator_name = (creator.name or creator.email) if creator else "—"
    po_date = po.po_date.strftime("%d %b %Y") if po.po_date else "—"
    expected_delivery = po.expected_delivery.strftime("%d %b %Y") if po.expected_delivery else "—"

    from app.modules.p2p.po_ref import po_label, tally_no  # lazy: keeps this module free of a p2p import at load time
    po_text = po_label(po)  # Tally PO number first once Accounts uploaded it, the portal number beside it
    po_row_label = "Tally PO Number" if tally_no(po) else "PO Number"
    subject = f"PO Approval Required — {po_text}"
    body_content = f"""
    <p style="margin:0 0 4px;font-size:14px;color:#1e293b;font-weight:700">Dear {approver.name or approver.email},</p>
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">A purchase order is awaiting your approval as <strong>{role_label}</strong>.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row(po_row_label, po_text, True)}
      {_sr_email_table_row("Against PR", pr.p2p_number, False)}
      {_sr_email_table_row("Vendor", po.vendor_name or "—", True)}
      {_sr_email_table_row("PO Date", po_date, False)}
      {_sr_email_table_row("Expected Delivery", expected_delivery, True)}
      {_sr_email_table_row("Department", pr.department or "—", False)}
      {_sr_email_table_row("Raised By", creator_name, True)}
    </table>
    <p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#64748b;margin:0 0 8px">Items</p>
    {_p2p_items_table_html(po.items)}
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail ERP Portal</strong></p>"""
    html = _p2p_email_shell("Purchase Order — Approval Required", po_text, "Pending Approval", "#f97316", body_content)

    success, error = await _send_graph_mail(sender_email, subject, html, approver.email, approver.name or approver.email, sender_name=sender_name)
    summary = (
        f"PO approval email ({role_label}) sent to {approver.email}."
        if success else f"PO approval email ({role_label}) to {approver.email} failed. {error}"
    )
    db.add(AuditLog(
        entity_type="p2p_request", entity_id=pr.id,
        action="email_sent" if success else "email_failed", performed_by_id=None, summary=summary,
    ))
    if not success:
        logger.warning("PO approval email failed: %s", error)
    return success


async def send_po_overdue_email(db: Session, po, buyer, days_overdue: int) -> bool:
    """Emails the buyer assigned to an overdue PO (or its creator, for an
    ad-hoc PO with no linked PR) that the vendor's expected delivery date has
    passed with no goods receipt yet. Called daily by the scheduled
    po_overdue_reminders task (see app/tasks/po_overdue_reminders.py) — one
    email per PO per day for as long as it stays overdue."""
    # A scheduled job: nobody caused it, and the service mailbox is for the Service module only (owner,
    # 2026-12-12) - mail_from returns None here, so the purchaser is told by bell / Teams only.
    sender = mail_from("p2p", db, why=f"PO overdue reminder {getattr(po, 'po_number', '')}")
    if not sender or not buyer or not buyer.email:
        return False
    sender_email, sender_name = sender

    expected_delivery = po.expected_delivery.strftime("%d %b %Y") if po.expected_delivery else "—"
    against_pr = po.p2p_request.p2p_number if po.p2p_request_id and po.p2p_request else "Ad-hoc (no linked PR)"
    day_word = "day" if days_overdue == 1 else "days"

    from app.modules.p2p.po_ref import po_label, tally_no
    po_text = po_label(po)
    po_row_label = "Tally PO Number" if tally_no(po) else "PO Number"
    subject = f"Purchase Order Overdue — {po_text}"
    body_content = f"""
    <p style="margin:0 0 4px;font-size:14px;color:#1e293b;font-weight:700">Dear {buyer.name or buyer.email},</p>
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">The vendor's expected delivery date for the purchase order below has passed and no goods have been received yet. Please follow up with the vendor.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row(po_row_label, po_text, True)}
      {_sr_email_table_row("Against PR", against_pr, False)}
      {_sr_email_table_row("Vendor", po.vendor_name or "—", True)}
      {_sr_email_table_row("Expected Delivery", expected_delivery, False)}
      {_sr_email_table_row("Days Overdue", f"{days_overdue} {day_word}", True)}
    </table>
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>Premnathrail ERP Portal</strong></p>"""
    html = _p2p_email_shell("Purchase Order — Delivery Overdue", po_text, "Overdue", "#dc2626", body_content)

    success, error = await _send_graph_mail(sender_email, subject, html, buyer.email, buyer.name or buyer.email, sender_name=sender_name)
    summary = (
        f"PO overdue email sent to {buyer.email} ({days_overdue} {day_word} overdue)."
        if success else f"PO overdue email to {buyer.email} failed. {error}"
    )
    db.add(AuditLog(
        entity_type="p2p_purchase_order", entity_id=po.id,
        action="email_sent" if success else "email_failed", performed_by_id=None, summary=summary,
    ))
    if not success:
        logger.warning("PO overdue email failed: %s", error)
    return success


async def send_technical_offer_request_email(
    db: Session, entity_type: str, entity_id: int, offer_number: str,
    universal_id: str, org_name: str, project_name: str, documents_link: str,
    actor_id: int | None, actor_name: str,
    reference_documents: list[dict] | None = None,
    actor_email: str | None = None,
    attachment_bytes: bytes | None = None,
    attachment_filename: str | None = None,
    response_due_date: "_dt.date | None" = None,
    remarks: str | None = None,
    open_link: str | None = None,
) -> tuple[bool, str]:
    """`open_link` = this requirement's page in R&D › Requirements (an "Open & Accept"
    button; accepting happens on that page after sign-in, never from the email itself).

    Emails R&D the Technical Offer Request PDF as a direct attachment (also
    already uploaded to SharePoint by the caller — see technical_offer_pdf.py /
    upload_bytes_to_sharepoint), with the offer number they must reference in
    their reply. Writes an AuditLog row either way (entity_type is "inquiry" or
    "tender"), which the Timeline tab picks up to show exactly when the request
    was sent.

    Sent "from" the acting user's own mailbox (actor_email), never the service mailbox
    (that is for the Service module only, owner 2026-12-12)."""
    # Always from the person who clicked Send (owner, 2026-12-12: the service mailbox is for the Service module only).
    sender_email = actor_email
    rnd_email = settings.RND_EMAIL
    if not sender_email:
        return False, "Your account has no email address, so the request can't be sent from your mailbox - ask an admin to add it."
    if not rnd_email:
        return False, "The R&D mailbox (RND_EMAIL) is not set on the server - ask an admin to add it to the backend .env."

    subject = f"New requirement {offer_number} for R&D — {universal_id}"
    ref_docs_html = ""
    if reference_documents:
        items = "".join(
            f'<li style="margin:0 0 6px"><a href="{escape(str(d["url"]))}" style="color:#2563eb">{escape(str(d.get("name") or ""))}</a></li>'
            for d in reference_documents if d.get("url")
        )
        if items:
            ref_docs_html = f"""
    <p style="margin:0 0 8px;font-size:13.5px;color:#1e293b;font-weight:700">Reference Documents</p>
    <ul style="margin:0 0 20px;padding-left:20px;font-size:13.5px;color:#475569">{items}</ul>"""
    body_content = f"""
    <p style="margin:0 0 16px;font-size:14px;color:#1e293b;font-weight:700">Dear R&amp;D Team,</p>
    <p style="margin:0 0 20px;font-size:14px;color:#475569;line-height:1.7">
      A new customer requirement has been sent to R&amp;D. {"The full details (Organization, Project, and Product Requirement) are in the attached PDF." if attachment_bytes else f'The full requirement is in the portal under <a href="{escape(documents_link)}" style="color:#2563eb">R&amp;D › Requirements</a>.'}
    </p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;margin-bottom:20px">
      {_sr_email_table_row("R&D ID", offer_number, True)}
      {_sr_email_table_row("Reference ID", universal_id, False)}
      {_sr_email_table_row("Organization", org_name or "—", True)}
      {_sr_email_table_row("Project", project_name or "—", False)}
      {_sr_email_table_row("Raised By", actor_name, True)}
      {_sr_email_table_row("Response Due Date", response_due_date.strftime("%d %b %Y"), False) if response_due_date else ""}
      {_sr_email_table_row("Remarks", remarks, True) if remarks else ""}
    </table>
    {f'''<p style="margin:0 0 20px;text-align:center">
      <a href="{escape(open_link)}" style="display:inline-block;padding:12px 28px;background:#16a34a;color:#fff;font-size:14px;font-weight:700;text-decoration:none;border-radius:8px">Open &amp; Accept</a>
    </p>
    <p style="margin:0 0 20px;font-size:12px;color:#64748b;text-align:center">Opens this requirement in the portal, where you can accept it.</p>''' if open_link else ""}
    <p style="margin:0 0 8px;font-size:13.5px;color:#1e293b;font-weight:700">Please quote <span style="color:#f97316">{offer_number}</span> in your reply.</p>
    {ref_docs_html}
    <p style="margin:0;font-size:14px;color:#1e293b">Regards,<br><strong>{actor_name}</strong></p>"""
    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9">
<div style="font-family:Arial,sans-serif;max-width:660px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:#fff;padding:20px 28px;border-bottom:3px solid #f97316">{_logo_header()}</div>
  <div style="background:#0f172a;padding:18px 28px">
    <p style="color:#94a3b8;font-size:11px;margin:0 0 4px;text-transform:uppercase;letter-spacing:1px">Requirement for R&amp;D</p>
    <h2 style="color:#fff;margin:0;font-size:20px;font-weight:700">{offer_number}</h2>
  </div>
  <div style="padding:28px">{body_content}</div>
  <div style="background:#f8fafc;padding:14px 28px;border-top:1px solid #e2e8f0">
    <p style="font-size:11px;color:#94a3b8;margin:0;text-align:center">This is an automated notification from the Premnathrail CRM.</p>
  </div>
</div>
</body></html>"""

    extra_attachments = None
    if attachment_bytes and attachment_filename:
        extra_attachments = [{
            "name": attachment_filename,
            "content_type": "application/pdf",
            "content_bytes": attachment_bytes,
        }]
    success, error = await _send_graph_mail(
        sender_email, subject, html, rnd_email, "R&D Team",
        extra_attachments=extra_attachments,
        sender_name=actor_name or actor_email,
    )
    summary = (
        f"Technical Offer Request {offer_number} sent to {rnd_email} from {sender_email}."
        if success else
        f"Technical Offer Request {offer_number} to {rnd_email} failed. {error}"
    )
    db.add(AuditLog(
        entity_type=entity_type, entity_id=entity_id,
        action="technical_offer_sent" if success else "technical_offer_failed",
        performed_by_id=actor_id, summary=summary,
    ))
    return success, error
