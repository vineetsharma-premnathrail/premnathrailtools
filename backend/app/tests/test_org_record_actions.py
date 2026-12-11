"""Organization / Users / My Approvals record actions (edit / reset to default / admin override), 2026-12-10.

Document details edit (company, plant, user — verified user documents only by an admin with a reason),
Security & Sessions reset to default, delegation edit (full before start, end date + reason while
running, none once ended), SoD mitigation and access review edit, admin-only HR record unlink."""
from datetime import date, timedelta

import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.grc import AccessReview, SodMitigation
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.modules.organization.models.approval import ApprovalDelegation, OrganizationSetting
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.branch_document import BranchDocument
from app.modules.organization.models.company import Company
from app.modules.organization.models.company_document import CompanyDocument


def _user(db, email, role="user", grants=None):
    u = User(email=email, name=email.split("@")[0].title(), role=role, is_active=True, granular_permissions=grants or [])
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _audits(db, action):
    db.expire_all()
    return db.query(AuditLog).filter(AuditLog.action == action).all()


# ------------------------------------------------------------------ company / plant documents

def test_company_document_details_edit_is_gated_and_audited(client, db):
    company = Company(name="Acme Rail", code="ACME")
    db.add(company)
    db.commit()
    doc = CompanyDocument(company_id=company.id, document_type="License", document_name="Factory licence", filename="f.pdf")
    db.add(doc)
    db.commit()
    viewer = _user(db, "viewer@x.com", grants=["organization:info.documents:view"])
    editor = _user(db, "editor@x.com", grants=["organization:info.documents:view", "organization:info.documents:edit"])

    r = client.patch(f"/api/v1/organization/company/documents/{doc.id}", json={"document_name": "New"}, headers=_h(viewer))
    assert r.status_code == 403, r.text

    r = client.patch(f"/api/v1/organization/company/documents/{doc.id}", json={"document_name": "Factory licence 2026", "expiry_date": "2027-03-31",
                                                                        "tags": ["fire", " "]}, headers=_h(editor))
    assert r.status_code == 200, r.text
    assert r.json()["document_name"] == "Factory licence 2026" and r.json()["tags"] == ["fire"]
    assert any("Factory licence 2026" in a.summary for a in _audits(db, "updated") if a.entity_type == "company_document")

    bad = client.patch(f"/api/v1/organization/company/documents/{doc.id}", json={"issue_date": "2027-04-30"}, headers=_h(editor))
    assert bad.status_code == 422 and "before the issue date" in bad.json()["detail"]
    blank = client.patch(f"/api/v1/organization/company/documents/{doc.id}", json={"document_name": "  "}, headers=_h(editor))
    assert blank.status_code == 422


def test_branch_document_details_edit(client, db):
    branch = Branch(name="Plant 1", code="P1")
    db.add(branch)
    db.commit()
    doc = BranchDocument(branch_id=branch.id, document_type="License", document_name="Pollution NOC", filename="n.pdf")
    db.add(doc)
    db.commit()
    editor = _user(db, "beditor@x.com", grants=["organization:branches.documents:edit"])
    other = _user(db, "bother@x.com", grants=["organization:branches.documents:view"])
    assert client.patch(f"/api/v1/organization/branches/{branch.id}/documents/{doc.id}", json={"status": "Expired"}, headers=_h(other)).status_code == 403
    r = client.patch(f"/api/v1/organization/branches/{branch.id}/documents/{doc.id}", json={"status": "Expired", "version": "2"}, headers=_h(editor))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "Expired" and r.json()["version"] == "2"
    wrong = client.patch(f"/api/v1/organization/branches/{branch.id + 99}/documents/{doc.id}", json={"status": "x"}, headers=_h(editor))
    assert wrong.status_code == 404


# ------------------------------------------------------------------ user documents

@pytest.fixture
def _hr_scope_open(monkeypatch):
    import app.modules.hr.services.approvals as hr_approvals
    monkeypatch.setattr(hr_approvals, "ensure_employee_in_scope", lambda db, viewer, target: None)


def test_user_document_edit_rules(client, db, _hr_scope_open):
    owner = _user(db, "owner@x.com", grants=["organization:users.documents:edit"])
    clerk = _user(db, "clerk@x.com", grants=["organization:users.documents:edit"])
    admin = _user(db, "admin@x.com", role="admin")
    plain = UserDocument(user_id=owner.id, document_type="ID Proof", document_name="PAN", filename="p.pdf")
    verified = UserDocument(user_id=owner.id, document_type="ID Proof", document_name="Aadhaar", filename="a.pdf",
                            verification_status="verified")
    db.add_all([plain, verified])
    db.commit()
    url = f"/api/v1/users/{owner.id}/documents"

    own = client.patch(f"{url}/{plain.id}", json={"document_number": "ABCDE1234F"}, headers=_h(owner))
    assert own.status_code == 403 and "your own documents" in own.json()["detail"]

    ok = client.patch(f"{url}/{plain.id}", json={"document_number": "ABCDE1234F"}, headers=_h(clerk))
    assert ok.status_code == 200, ok.text
    assert ok.json()["document_number"] == "ABCDE1234F"

    locked = client.patch(f"{url}/{verified.id}", json={"document_number": "9999"}, headers=_h(clerk))
    assert locked.status_code == 403 and "Only a portal admin" in locked.json()["detail"]
    no_reason = client.patch(f"{url}/{verified.id}", json={"document_number": "9999"}, headers=_h(admin))
    assert no_reason.status_code == 422 and "Reason for admin override" in no_reason.json()["detail"]
    db.expire_all()
    assert db.get(UserDocument, verified.id).document_number is None  # nothing saved on a refused edit

    done = client.patch(f"{url}/{verified.id}", json={"document_number": "9999", "override_reason": "Typo in the Aadhaar number"},
                        headers=_h(admin))
    assert done.status_code == 200, done.text
    audit = _audits(db, "admin_override_edit")
    assert len(audit) == 1 and "Typo in the Aadhaar number" in audit[0].summary


# ------------------------------------------------------------------ security reset

def test_security_reset_to_default(client, db):
    admin = _user(db, "secadmin@x.com", role="admin")
    viewer = _user(db, "secview@x.com", grants=["organization:security:view"])
    r = client.put("/api/v1/organization/security/settings", json={"idle_timeout_minutes": 30, "max_sessions_per_user": 3}, headers=_h(admin))
    assert r.status_code == 200, r.text
    assert client.post("/api/v1/organization/security/settings/reset", headers=_h(viewer)).status_code == 403
    r = client.post("/api/v1/organization/security/settings/reset", headers=_h(admin))
    assert r.status_code == 200, r.text
    assert r.json()["values"] == r.json()["defaults"]
    db.expire_all()
    assert db.query(OrganizationSetting).filter(OrganizationSetting.key == "security").first() is None
    assert any("idle_timeout_minutes 30" in a.summary for a in _audits(db, "reset"))


# ------------------------------------------------------------------ delegations

def _delegation(db, delegator, delegate, start, end, active=True):
    d = ApprovalDelegation(delegator_id=delegator.id, delegate_id=delegate.id, start_date=start, end_date=end,
                           created_by_id=delegator.id, is_active=active)
    db.add(d)
    db.commit()
    db.refresh(d)
    return d


def test_delegation_edit_rules(client, db):
    today = date.today()
    me = _user(db, "away@x.com")
    stand_in = _user(db, "standin@x.com")
    other = _user(db, "other2@x.com")
    stranger = _user(db, "stranger@x.com")

    upcoming = _delegation(db, me, stand_in, today + timedelta(days=3), today + timedelta(days=5))
    r = client.patch(f"/api/v1/organization/delegations/{upcoming.id}", json={"delegate_id": other.id, "reason": "Leave",
                                                                      "end_date": str(today + timedelta(days=9))}, headers=_h(me))
    assert r.status_code == 200, r.text
    assert r.json()["delegate_id"] == other.id and r.json()["reason"] == "Leave"
    assert client.patch(f"/api/v1/organization/delegations/{upcoming.id}", json={"reason": "x"}, headers=_h(stranger)).status_code == 403
    past = client.patch(f"/api/v1/organization/delegations/{upcoming.id}", json={"start_date": str(today - timedelta(days=1))}, headers=_h(me))
    assert past.status_code == 422

    running = _delegation(db, me, stand_in, today - timedelta(days=1), today + timedelta(days=2))
    fixed = client.patch(f"/api/v1/organization/delegations/{running.id}", json={"delegate_id": other.id}, headers=_h(me))
    assert fixed.status_code == 409 and "End now" in fixed.json()["detail"]
    longer = client.patch(f"/api/v1/organization/delegations/{running.id}", json={"end_date": str(today + timedelta(days=7))}, headers=_h(me))
    assert longer.status_code == 200, longer.text

    ended = _delegation(db, me, stand_in, today - timedelta(days=5), today + timedelta(days=1), active=False)
    assert client.patch(f"/api/v1/organization/delegations/{ended.id}", json={"reason": "x"}, headers=_h(me)).status_code == 409
    assert _audits(db, "updated")


# ------------------------------------------------------------------ SoD mitigation / access review

def test_mitigation_and_review_edit(client, db):
    editor = _user(db, "grc@x.com", grants=["organization:grc:view", "organization:grc:edit",
                                            "organization:access_reviews:view", "organization:access_reviews:edit"])
    viewer = _user(db, "grcview@x.com", grants=["organization:grc:view", "organization:access_reviews:view"])
    target = _user(db, "held@x.com")
    m = SodMitigation(user_id=target.id, rule_id="R1", reason="Manager checks", mitigated_by_id=editor.id)
    db.add(m)
    review = AccessReview(period="2026-Q4", status="open", started_by_id=editor.id)
    closed = AccessReview(period="2026-Q3", status="closed", started_by_id=editor.id)
    db.add_all([review, closed])
    db.commit()

    assert client.patch(f"/api/v1/organization/grc/sod/mitigations/{m.id}", json={"reason": "x"}, headers=_h(viewer)).status_code == 403
    r = client.patch(f"/api/v1/organization/grc/sod/mitigations/{m.id}", json={"reason": "Accounts head checks every voucher",
                                                                       "valid_to": "2027-03-31"}, headers=_h(editor))
    assert r.status_code == 200, r.text
    assert r.json()["reason"] == "Accounts head checks every voucher"
    blank = client.patch(f"/api/v1/organization/grc/sod/mitigations/{m.id}", json={"reason": " "}, headers=_h(editor))
    assert blank.status_code == 400
    assert _audits(db, "sod_mitigation_changed")

    due = str(date.today() + timedelta(days=10))
    r = client.patch(f"/api/v1/organization/grc/reviews/{review.id}", json={"period": "2026-Q4 (Plant 1)", "due_date": due}, headers=_h(editor))
    assert r.status_code == 200, r.text
    assert r.json()["period"] == "2026-Q4 (Plant 1)" and str(r.json()["due_date"]) == due
    assert client.patch(f"/api/v1/organization/grc/reviews/{closed.id}", json={"period": "x"}, headers=_h(editor)).status_code == 409
    assert client.patch(f"/api/v1/organization/grc/reviews/{review.id}", json={"period": "y"}, headers=_h(viewer)).status_code == 403


# ------------------------------------------------------------------ HR record unlink

def test_hr_record_unlink_is_admin_only_with_reason(client, db):
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    account = _user(db, "linked@x.com")
    hr_editor = _user(db, "hred@x.com", grants=["organization:users:edit"])
    admin = _user(db, "unlinkadmin@x.com", role="admin")
    profile = HrEmployeeProfile(user_id=account.id, full_name="Linked Person", employee_code="E-77", portal_access=True)
    db.add(profile)
    db.commit()
    doc = UserDocument(user_id=account.id, hr_profile_id=profile.id, document_type="ID Proof", document_name="PAN", filename="p.pdf")
    db.add(doc)
    db.commit()
    url = f"/api/v1/users/{account.id}/hr-record/unlink"

    assert client.post(url, json={"reason": "Linked to the wrong person"}, headers=_h(hr_editor)).status_code == 403
    short = client.post(url, json={"reason": "wrong"}, headers=_h(admin))
    assert short.status_code == 422
    r = client.post(url, json={"reason": "Linked to the wrong person by mistake"}, headers=_h(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(HrEmployeeProfile, profile.id).user_id is None
    assert db.get(UserDocument, doc.id).user_id is None and db.get(UserDocument, doc.id).hr_profile_id == profile.id
    assert len(_audits(db, "admin_override_hr_unlink")) == 1
    again = client.post(url, json={"reason": "Linked to the wrong person by mistake"}, headers=_h(admin))
    assert again.status_code == 404


def test_user_document_number_is_masked_in_the_audit_trail(client, db, _hr_scope_open):
    owner = _user(db, "pan@x.com")
    clerk = _user(db, "panclerk@x.com", grants=["organization:users.documents:edit"])
    admin = _user(db, "panadmin@x.com", role="admin")
    plain = UserDocument(user_id=owner.id, document_type="ID Proof", document_name="PAN", filename="p.pdf", document_number="AAAPL1234C")
    verified = UserDocument(user_id=owner.id, document_type="ID Proof", document_name="Aadhaar", filename="a.pdf",
                            document_number="123412345678", verification_status="verified")
    db.add_all([plain, verified])
    db.commit()
    url = f"/api/v1/users/{owner.id}/documents"
    assert client.patch(f"{url}/{plain.id}", json={"document_number": "BBBPL9876D"}, headers=_h(clerk)).status_code == 200
    assert client.patch(f"{url}/{verified.id}", json={"document_number": "999988887777", "override_reason": "Wrong Aadhaar typed by HR"},
                        headers=_h(admin)).status_code == 200
    db.expire_all()
    rows = db.query(AuditLog).filter(AuditLog.entity_type == "user_document").all()
    assert rows
    blob = " ".join(f"{a.summary} {a.old_value} {a.new_value}" for a in rows)
    for full in ("AAAPL1234C", "BBBPL9876D", "123412345678", "999988887777"):
        assert full not in blob
    assert "9876D"[-4:] in blob and "7777" in blob


def test_user_document_joining_and_sensitive_guards(client, db, _hr_scope_open):
    owner = _user(db, "join@x.com")
    clerk = _user(db, "joinclerk@x.com", grants=["organization:users.documents:edit"])
    pan = UserDocument(user_id=owner.id, document_type="ID Proof", document_name="PAN card", filename="p.pdf",
                       checklist_key="pan", confidentiality="HR Only", created_by_id=clerk.id)  # uploader may open an HR Only file
    db.add(pan)
    db.commit()
    url = f"/api/v1/users/{owner.id}/documents/{pan.id}"
    t = client.patch(url, json={"document_type": "Other"}, headers=_h(clerk))
    assert t.status_code == 422 and "joining document" in t.json()["detail"]
    c = client.patch(url, json={"confidentiality": "Internal"}, headers=_h(clerk))
    assert c.status_code == 422 and "HR Only" in c.json()["detail"]
    db.expire_all()
    got = db.get(UserDocument, pan.id)
    assert got.document_type == "ID Proof" and got.confidentiality == "HR Only"
    ok = client.patch(url, json={"remarks": "Self-attested copy"}, headers=_h(clerk))
    assert ok.status_code == 200, ok.text
