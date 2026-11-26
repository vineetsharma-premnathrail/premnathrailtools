"""Line items shown in the approval email / confirm page of a payment run: who each vendor's money goes to.

Masked account numbers only (last 4 digits). organization/services/approval_mail.py lists its provider modules in
_PROVIDER_MODULES; accounts/access.py also imports this module, so the provider is registered whenever the Finance
routes are loaded.
"""
from sqlalchemy.orm import Session

from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services.approval_mail import money, register_email_lines

PAYMENT_RUN_KEY = "accounts.payment_run"


def _payment_run_lines(db: Session, req: ApprovalRequest, reader: User) -> dict | None:
    rows = (req.context or {}).get("beneficiary_rows") or []
    if not rows:
        return None
    recent = (req.context or {}).get("recent_bank_change") or ""
    out = [[r.get("vendor") or "", r.get("pays") or "", r.get("account_masked") or "not set", r.get("ifsc") or "not set",
            money(r.get("amount") or 0)] for r in rows]
    title = "Who gets paid (bank details as frozen on this run)"
    if recent:
        title += f" - bank details changed in the last {(req.context or {}).get('recent_bank_change_days', 7)} days: {recent}"
    return {"title": title, "columns": ["Vendor", "Pays (account holder)", "Account", "IFSC", "Amount"],
            "align": ["l", "l", "l", "l", "r"], "rows": out}


register_email_lines(PAYMENT_RUN_KEY, _payment_run_lines)
