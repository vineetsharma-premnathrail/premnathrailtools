"""HR leave, owner asks of 2026-12-04:
#16 applying for leave mails the approver Approve / Reject links, and the mail
    shows the employee, leave type, dates with half-day sessions, days, reason
    and the balance left after approval;
#17 leave counts only after approval (no deduction / attendance on apply);
"Paid Leave" is the one leave type: it is made on first use, other types are
never deleted, and leave types are always paid with no per-type rules."""
from datetime import date

import pytest

from app.core.config import settings
from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveType
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services import approval_mail as mail
from app.tests.test_cov_hr_support import *  # noqa: F401,F403

L = f"{HR}/leave"


@pytest.fixture
def sent(monkeypatch):
    out: list[tuple[int, int]] = []
    monkeypatch.setattr(settings, "SENDER_EMAIL", "erp@example.com")
    monkeypatch.setattr(mail, "_submit_job", lambda step_id, user_id, sender=None: out.append((step_id, user_id)))
    import app.utils.email as email_mod
    monkeypatch.setattr(email_mod, "mail_from", lambda module, db=None, why="": ("req@example.com", "Requester"))
    return out


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1", "Mon-Sat")
    mgr = make_user(db, "pl.manager@premnathrail.com", apps=("hr",), branch_id=plant.id)
    emp = make_user(db, "pl.emp@premnathrail.com", apps=("hr",), branch_id=plant.id, reporting_manager_id=mgr.id)
    make_profile(db, emp, employee_code="EMP-042")
    pl = make_leave_type(db, "PL", "Paid Leave", 12)
    make_balance(db, emp, pl, 2026, allotted=10)
    return {"mgr": mgr, "emp": emp, "pl": pl}


def _apply(client, user, lt, start, end, fs="full", ts="full", reason="Sister's wedding"):
    return client.post(f"{L}/requests", data={
        "leave_type_id": str(lt.id), "from_date": start.isoformat(), "to_date": end.isoformat(),
        "from_session": fs, "to_session": ts, "reason": reason}, headers=hdr(user))


def _bal(db, user, lt):
    db.expire_all()
    return db.query(HrLeaveBalance).filter_by(user_id=user.id, leave_type_id=lt.id, year=2026).one()


def test_leave_apply_mails_approver_with_dates_days_and_balance(client, db, org, sent):
    emp, mgr, pl = org["emp"], org["mgr"], org["pl"]
    # Mon 02-11 from the second half to Wed 04-11 till the first half = 0.5 + 1 + 0.5 = 2 days.
    r = _apply(client, emp, pl, date(2026, 11, 2), date(2026, 11, 4), fs="second_half", ts="first_half")
    assert r.status_code == 200, r.text
    leave = r.json()

    areq = db.query(ApprovalRequest).filter_by(entity_type="hr_leave_request", entity_id=leave["id"]).one()
    step = next(s for s in areq.steps if s.approver_id == mgr.id)
    assert (step.id, mgr.id) in sent  # the manager's Approve / Reject mail is queued

    subject, html = mail.build_email(db, step, mgr)
    assert leave["request_no"] in subject
    for text in (
        "Pl Emp (EMP-042)", "Paid Leave",
        "02-11-2026 (from the second half) to 04-11-2026 (till the first half)",
        "2 days", "Sister&#x27;s wedding",
        "8 days (now 10 days)",  # balance after approval
        ">Approve<", ">Reject<",
    ):
        assert text in html, text


def test_single_half_day_shown_with_its_session(client, db, org, sent):
    emp, mgr, pl = org["emp"], org["mgr"], org["pl"]
    r = _apply(client, emp, pl, date(2026, 11, 5), date(2026, 11, 5), fs="first_half", ts="first_half")
    assert r.status_code == 200, r.text
    areq = db.query(ApprovalRequest).filter_by(entity_type="hr_leave_request", entity_id=r.json()["id"]).one()
    step = next(s for s in areq.steps if s.approver_id == mgr.id)
    _subject, html = mail.build_email(db, step, mgr)
    assert "05-11-2026 (first half)" in html and "0.5 days" in html


def test_leave_counts_only_after_approval(client, db, org):
    emp, mgr, pl = org["emp"], org["mgr"], org["pl"]
    r = _apply(client, emp, pl, date(2026, 11, 2), date(2026, 11, 3))
    assert r.status_code == 200, r.text
    assert _bal(db, emp, pl).used == Decimal("0")
    assert db.query(HrAttendance).filter_by(user_id=emp.id).count() == 0

    r = client.post(f"{L}/requests/{r.json()['id']}/approve", json={}, headers=hdr(mgr))
    assert r.status_code == 200, r.text
    assert _bal(db, emp, pl).used == Decimal("2")
    assert {a.status for a in db.query(HrAttendance).filter_by(user_id=emp.id).all()} == {"on_leave"}


def test_paid_leave_is_made_once_and_other_types_are_kept(client, db):
    hr = make_user(db, "pl.hr@premnathrail.com")
    cl = make_leave_type(db, "CL", "Casual Leave", 8)
    for _ in range(2):
        r = client.get(f"{L}/types", headers=hdr(hr))
        assert r.status_code == 200, r.text
    db.expire_all()
    paid = db.query(HrLeaveType).filter_by(name="Paid Leave").all()
    assert len(paid) == 1 and paid[0].code == "PL" and paid[0].is_paid and paid[0].is_active
    assert db.get(HrLeaveType, cl.id) is not None and db.get(HrLeaveType, cl.id).is_active
    assert {t["name"] for t in r.json()} == {"Paid Leave", "Casual Leave"}


def test_existing_paid_leave_is_reused_and_reactivated(client, db):
    hr = make_user(db, "pl.hr2@premnathrail.com")
    old = make_leave_type(db, "PAID", "paid leave", 15, is_active=False)
    r = client.get(f"{L}/types", headers=hdr(hr))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.query(HrLeaveType).count() == 1
    assert db.get(HrLeaveType, old.id).is_active is True


def test_leave_type_is_always_paid_and_rule_fields_are_ignored(client, db):
    hr = make_user(db, "pl.hr3@premnathrail.com", role="admin")
    r = client.post(f"{L}/types", json={
        "code": "xl", "name": "Extra Leave", "annual_quota": 3, "is_paid": False, "carry_forward": True,
        "max_carry_forward": 0, "requires_document_after_days": 1, "gender_restriction": "female", "max_consecutive_days": 1,
    }, headers=hdr(hr))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["code"] == "XL" and body["is_paid"] is True and body["carry_forward"] is False
    assert body["requires_document_after_days"] is None and body["gender_restriction"] is None

    lwp = make_leave_type(db, "LWP", "Leave Without Pay", 0, is_paid=False)
    r = client.patch(f"{L}/types/{lwp.id}", json={"name": "Leave Without Pay", "is_paid": False}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert r.json()["is_paid"] is True
