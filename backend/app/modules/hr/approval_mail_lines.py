"""Details shown in the approval email / confirm page of an HR leave request
(owner requirement #16, 2026-12-04): employee, leave type, dates with half-day
sessions, number of days, reason and the balance left after approval.

organization/services/approval_mail.py lists this module in _PROVIDER_MODULES
and imports it on first use.
"""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveRequest, HrLeaveType
from app.modules.hr.services.approvals import LEAVE_KEY
from app.modules.hr.services.calendar import person_name, profile_of_user
from app.modules.hr.services.leave import fmt_date, fmt_days, get_balance
from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services.approval_mail import register_email_lines

_START = {"first_half": "first half only", "second_half": "from the second half"}
_END = {"first_half": "till the first half"}
_SINGLE = {"full": "full day", "first_half": "first half", "second_half": "second half"}


def leave_dates_text(lr: HrLeaveRequest) -> str:
    """'05-11-2026 (first half)' or '02-11-2026 (from the second half) to 04-11-2026 (till the first half)'."""
    if lr.from_date == lr.to_date:
        session = lr.from_session if lr.from_session != "full" else lr.to_session
        return f"{fmt_date(lr.from_date)} ({_SINGLE.get(session, session)})"
    start = fmt_date(lr.from_date) + (f" ({_START[lr.from_session]})" if lr.from_session in _START else "")
    end = fmt_date(lr.to_date) + (f" ({_END[lr.to_session]})" if lr.to_session in _END else "")
    return f"{start} to {end}"


def _balance_after_text(db: Session, lr: HrLeaveRequest, lt: HrLeaveType | None) -> str:
    if lt is not None and not lt.is_paid:
        return "Not deducted (unpaid leave)"
    bal = get_balance(db, lr.profile_id, lr.leave_type_id, lr.from_date.year) if lr.profile_id else None
    if bal is None:
        return f"No balance allotted for {lr.from_date.year}"
    available = Decimal(bal.available)
    after = available - Decimal(lr.days)
    return f"{fmt_days(after)} (now {fmt_days(available)})"


def _leave_lines(db: Session, req: ApprovalRequest, reader: User) -> dict | None:
    lr = db.get(HrLeaveRequest, req.entity_id)
    if lr is None:
        return None
    # The employee is the HR record; the account (when there is one) only supplies the display name.
    profile = db.get(HrEmployeeProfile, lr.profile_id) if lr.profile_id else (profile_of_user(db, lr.user_id) if lr.user_id else None)
    emp = db.get(User, profile.user_id if profile is not None and profile.user_id else lr.user_id) if (lr.user_id or (profile and profile.user_id)) else None
    code = profile.employee_code if profile and profile.employee_code else None
    lt = db.get(HrLeaveType, lr.leave_type_id)
    name = person_name(profile, emp) if (profile is not None or emp is not None) else "Employee"
    rows = [
        ["Employee", f"{name} ({code})" if code else name],
        ["Leave type", lt.name if lt else ""],
        ["Dates", leave_dates_text(lr)],
        ["Number of days", fmt_days(lr.days)],
        ["Reason", lr.reason or ""],
        ["Balance after approval", _balance_after_text(db, lr, lt)],
    ]
    if lr.contact_during_leave:
        rows.append(["Contact during leave", lr.contact_during_leave])
    return {"title": f"Leave request {lr.request_no}", "columns": ["Detail", "Value"], "align": ["l", "l"], "rows": rows}


register_email_lines(LEAVE_KEY, _leave_lines)
