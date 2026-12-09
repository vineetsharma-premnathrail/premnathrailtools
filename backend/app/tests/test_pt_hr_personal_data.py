"""PT-2026-12-08-1 (white-hat, authorized): HR personal data exposure (row A13).

Statutory IDs (PAN / Aadhaar / UAN / ESIC) and personal details must reach only
roles holding the matching employee-record feature ('Statutory IDs' /
'Personal details & contact'), on every path: record JSON, document lists,
generated documents and the audit trail. Every number and name here is made
up (fake PAN pattern, Aadhaar with a valid check digit generated at run time).

xfail(strict=True) = open finding PT-HR-nn (see the engagement report)."""
from datetime import date

import pytest

from app.auth.jwt_handler import create_access_token
from app.core.permission_registry import can_feature
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.schemas.employee_profile import aadhaar_checksum_ok
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.tests.test_cov_hr_support import HR, make_user as make_legacy_user

FAKE_PAN = "AAAPZ0000Z"          # pattern-valid, obviously fake
FAKE_DOC_PAN = "BBBPZ1111Z"      # number typed on the uploaded PAN-card document
FAKE_PHONE = "9000000017"
FAKE_FATHER = "Testfather Placeholder"


def _fake_aadhaar(prefix: str = "29999999999") -> str:
    return next(prefix + d for d in "0123456789" if aadhaar_checksum_ok(prefix + d))


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants=(), **fields):
    """Roles-era user: deny by default, only the listed grants."""
    u = User(email=email, name=email.split("@")[0].replace(".", " ").title(), role="user", is_active=True,
             granular_permissions=list(grants), **fields)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# HR clerk: may open employee records and their documents, but holds neither
# 'Statutory IDs' nor 'Personal details & contact'.
CLERK = ["hr:employees:view", "hr:employees.documents:view", "hr:employees.documents:export"]


@pytest.fixture
def world(db):
    emp = _user(db, "pt.pd.emp@premnathrail.com", ["hr:me:view"])
    aadhaar = _fake_aadhaar()
    prof = HrEmployeeProfile(user_id=emp.id, employment_status="active", employee_code="PTPD1", pan_number=FAKE_PAN,
                             aadhaar_number=aadhaar, aadhaar_last4=aadhaar[-4:], uan_number="100000000001",
                             personal_phone=FAKE_PHONE, father_name=FAKE_FATHER, date_of_birth=date(1990, 5, 17))
    db.add(prof)
    db.flush()
    doc = UserDocument(user_id=emp.id, document_type="PAN Card", document_name="PAN card", filename="pan.pdf",
                       document_number=FAKE_DOC_PAN, checklist_key="pan", confidentiality="HR Only")
    db.add(doc)
    db.commit()
    clerk = _user(db, "pt.pd.clerk@premnathrail.com", CLERK)
    return {"emp": emp, "prof": prof, "doc": doc, "clerk": clerk, "aadhaar": aadhaar}


def test_pt_hr_precondition_clerk_lacks_statutory_and_personal(db, world):
    clerk = world["clerk"]
    assert not can_feature(clerk, "hr", "employees", "statutory_ids", "view")
    assert not can_feature(clerk, "hr", "employees", "personal", "view")
    assert can_feature(clerk, "hr", "employees", "documents", "view")


def test_pt_hr_record_json_masks_statutory_and_personal(client, db, world):
    """Control (passes): the employee record JSON blanks both sections for the clerk."""
    r = client.get(f"{HR}/employees/{world['emp'].id}", headers=_hdr(world["clerk"]))
    assert r.status_code == 200, r.text
    body = r.json()
    for f in ("pan_number", "aadhaar_number", "aadhaar_last4", "uan_number", "personal_phone", "father_name", "date_of_birth"):
        assert body.get(f) is None, f
    assert FAKE_PAN not in r.text and world["aadhaar"] not in r.text


# ---------------------------------------------------------------- PT-HR-02

@pytest.mark.xfail(strict=True, reason="PT-HR-02: document_number (the PAN / Aadhaar typed on an identity document) is "
                                       "returned in the documents list to roles without the Statutory IDs feature")
def test_pt_hr_02_document_number_bypasses_statutory_switch(client, db, world):
    r = client.get(f"{HR}/employees/{world['emp'].id}/documents", headers=_hdr(world["clerk"]))
    assert r.status_code == 200, r.text
    assert FAKE_DOC_PAN not in r.text


# ---------------------------------------------------------------- PT-HR-03

@pytest.mark.xfail(strict=True, reason="PT-HR-03: the audit trail stores employee personal details (phone, date of birth, "
                                       "father's name, family) in clear; any Audit Logs viewer reads them without HR access")
def test_pt_hr_03_audit_log_shows_personal_details_to_non_hr(client, db):
    hr = make_legacy_user(db, "pt.pd.hr@premnathrail.com", apps=("hr",))
    auditor = _user(db, "pt.pd.auditor@premnathrail.com", ["organization:audit_logs:view"])
    assert "hr" not in auditor.get_apps()
    aadhaar = _fake_aadhaar("39999999999")
    r = client.post(f"{HR}/employees/workers", headers=_hdr(hr), json={
        "full_name": "Pt Sample Worker", "worker_type": "factory", "is_draft": True, "personal_phone": FAKE_PHONE,
        "father_name": FAKE_FATHER, "date_of_birth": "1990-05-17", "pan_number": FAKE_PAN, "aadhaar_number": aadhaar})
    assert r.status_code == 201, r.text
    r = client.get("/api/v1/organization/audit-logs", params={"entity_type": "hr_employee_profile"}, headers=_hdr(auditor))
    assert r.status_code == 200, r.text
    assert r.json(), "no audit row written for the new HR record"
    text = r.text
    # Statutory numbers are masked (control, holds today):
    assert FAKE_PAN not in text and aadhaar not in text
    # Personal details should be masked too (finding):
    assert FAKE_PHONE not in text and FAKE_FATHER not in text and "1990-05-17" not in text


# ---------------------------------------------------------------- PT-HR-04

@pytest.mark.xfail(strict=True, reason="PT-HR-04: the Induction certificate prints Father's name for roles without the "
                                       "'Personal details & contact' feature")
def test_pt_hr_04_induction_certificate_ignores_personal_switch(client, db, world, monkeypatch):
    prof = HrEmployeeProfile(user_id=None, full_name="Pt Induction Worker", employment_status="active",
                             employee_code="PTPD2", father_name=FAKE_FATHER, safety_induction_status="completed",
                             safety_induction_date=date(2026, 10, 1))
    db.add(prof)
    db.commit()
    # Render the certificate spec as text instead of a real PDF (no LaTeX / SharePoint needed).
    monkeypatch.setattr("app.modules.quality.reports.render.render_pdf", lambda spec, footer: repr(spec).encode())
    r = client.get(f"{HR}/employees/profiles/{prof.id}/induction-certificate.pdf", headers=_hdr(world["clerk"]))
    assert r.status_code == 200, r.text[:300]
    assert FAKE_FATHER.encode() not in r.content


# ---------------------------------------------------------------- documents between employees (passed)

def test_pt_hr_employee_cannot_list_or_open_another_employees_documents(client, db, world):
    other = _user(db, "pt.pd.other@premnathrail.com", ["hr:me:view", "hr:me:create", "hr:me:edit"])
    emp_id, doc_id = world["emp"].id, world["doc"].id
    assert client.get(f"{HR}/employees/{emp_id}/documents", headers=_hdr(other)).status_code == 403
    assert client.get(f"{HR}/employees/{emp_id}/documents/{doc_id}/content", headers=_hdr(other)).status_code == 403
    # My HR is bound to the caller: another person's document id is not found.
    r = client.get(f"{HR}/employees/me/documents/{doc_id}/content", headers=_hdr(other))
    assert r.status_code == 404 and FAKE_DOC_PAN not in r.text
    assert client.get(f"{HR}/employees/{emp_id}", headers=_hdr(other)).status_code == 403


def test_pt_hr_employee_does_not_see_own_hr_only_identity_document(client, db, world):
    r = client.get(f"{HR}/employees/me/documents", headers=_hdr(world["emp"]))
    assert r.status_code == 200 and r.json() == []


def test_pt_hr_users_module_documents_need_hr_documents_feature(client, db, world):
    """Users > Documents tick alone does not open an HR-only identity document."""
    it = _user(db, "pt.pd.it@premnathrail.com", ["organization:users:view", "organization:users.documents:view",
                                                 "organization:users.documents:export"])
    r = client.get(f"/api/v1/users/{world['emp'].id}/documents", headers=_hdr(it))
    assert r.status_code in (200, 403), r.text
    assert FAKE_DOC_PAN not in r.text


def test_pt_hr_self_update_cannot_set_statutory_or_org_fields(client, db, world):
    emp = world["emp"]
    emp.granular_permissions = ["hr:me:view", "hr:me:edit"]
    db.commit()
    r = client.patch(f"{HR}/employees/me", headers=_hdr(emp), json={"pan_number": "CCCPZ2222Z", "employment_status": "exited"})
    # Direct self-edit is retired (2026-12-09, 409); unknown fields were dropped (200) or refused before.
    assert r.status_code in (200, 403, 409, 422)
    assert FAKE_PAN not in r.text or r.status_code == 200
    db.expire_all()
    p = db.get(HrEmployeeProfile, world["prof"].id)
    assert p.pan_number == FAKE_PAN and p.employment_status == "active"
