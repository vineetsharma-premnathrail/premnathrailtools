"""HR employee documents from past employers (document type "Previous Employment": company name required,
optional From / To period) and the company Induction certificate PDF (in-app preview + download).
Owner's requests of 2026-12-04. Every name here is made up."""
from datetime import date

from app.core.config import settings
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.routes import employees as employees_routes
from app.modules.main.models.user_document import UserDocument
from app.tests.test_cov_hr_support import HR, hdr, make_user

WORKERS = f"{HR}/employees/workers"


def _worker(client, hr) -> int:
    r = client.post(WORKERS, json={"full_name": "Sample Worker", "worker_type": "factory", "is_draft": True}, headers=hdr(hr))
    assert r.status_code == 201, r.text
    return r.json()["profile_id"]


def _fake_sharepoint(monkeypatch):
    calls = []

    async def fake_upload(site_id, folder_path, file):
        calls.append(folder_path)
        return {"name": file.filename, "size": 12, "path": f"{folder_path}/{file.filename}", "webUrl": "https://example.invalid/f"}

    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "test-site")
    monkeypatch.setattr(employees_routes, "upload_file_to_sharepoint", fake_upload)
    return calls


def _upload(client, hr, profile_id, name, **form):
    data = {"document_type": "Previous Employment", "document_name": name, **form}
    return client.post(f"{WORKERS}/{profile_id}/documents", data=data,
                       files={"file": (f"{name}.pdf", b"%PDF-1.4 sample", "application/pdf")}, headers=hdr(hr))


def test_previous_employment_documents_keep_company_and_period(client, db, monkeypatch):
    hr = make_user(db, "hr.prevemp@premnathrail.com", apps=("hr",))
    pid = _worker(client, hr)
    calls = _fake_sharepoint(monkeypatch)

    # Several files for the same past employer, one per upload.
    r = _upload(client, hr, pid, "Experience letter", previous_company="  Sample Engineering Pvt Ltd ",
                period_from="2019-04-01", period_to="2023-03-31")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["document_type"] == "Previous Employment"
    assert body["previous_company"] == "Sample Engineering Pvt Ltd"
    assert body["period_from"] == "2019-04-01" and body["period_to"] == "2023-03-31"
    r = _upload(client, hr, pid, "Payslip March 2023", previous_company="Sample Engineering Pvt Ltd")
    assert r.status_code == 201, r.text
    assert r.json()["period_from"] is None
    assert len(calls) == 2

    listed = client.get(f"{WORKERS}/{pid}/documents", headers=hdr(hr))
    assert listed.status_code == 200, listed.text
    assert {d["previous_company"] for d in listed.json()} == {"Sample Engineering Pvt Ltd"}
    row = db.query(UserDocument).filter(UserDocument.hr_profile_id == pid, UserDocument.document_name == "Experience letter").one()
    assert row.period_to == date(2023, 3, 31)


def test_previous_employment_needs_company_and_a_sane_period(client, db, monkeypatch):
    hr = make_user(db, "hr.prevemp2@premnathrail.com", apps=("hr",))
    pid = _worker(client, hr)
    calls = _fake_sharepoint(monkeypatch)

    r = _upload(client, hr, pid, "Relieving letter")
    assert r.status_code == 422 and "previous company's name" in r.text
    r = _upload(client, hr, pid, "Relieving letter", previous_company="Sample Works", period_from="2023-03-31",
                period_to="2019-04-01")
    assert r.status_code == 422 and "is before 'From'" in r.text
    assert calls == []  # nothing reached SharePoint

    # Company / period are dropped on other document types.
    r = client.post(f"{WORKERS}/{pid}/documents",
                    data={"document_type": "ID Proof", "document_name": "Voter ID", "previous_company": "Sample Works"},
                    files={"file": ("voter.pdf", b"%PDF-1.4 sample", "application/pdf")}, headers=hdr(hr))
    assert r.status_code == 201, r.text
    assert r.json()["previous_company"] is None


def test_worker_checklist_previous_employment_type(client, db, monkeypatch):
    """The worker form's document checklist picks type `previous_employment`: company required, HR only."""
    hr = make_user(db, "hr.prevemp3@premnathrail.com", apps=("hr",))
    pid = _worker(client, hr)
    _fake_sharepoint(monkeypatch)

    def up(**form):
        return client.post(f"{WORKERS}/{pid}/documents", data={"checklist_key": "previous_employment", **form},
                           files={"file": ("relieving.pdf", b"%PDF-1.4 sample", "application/pdf")}, headers=hdr(hr))

    r = up()
    assert r.status_code == 422 and "previous company's name" in r.text
    r = up(previous_company="Sample Works", period_from="2020-01-01")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["document_type"] == "Previous Employment" and body["previous_company"] == "Sample Works"
    assert body["confidentiality"] == "HR Only"


def test_induction_certificate_pdf_only_after_induction_completed(client, db):
    hr = make_user(db, "hr.induction@premnathrail.com", apps=("hr",))
    pid = _worker(client, hr)
    url = f"{HR}/employees/profiles/{pid}/induction-certificate.pdf"

    r = client.get(url, headers=hdr(hr))
    assert r.status_code == 409 and "isn't marked Completed" in r.text

    profile = db.get(HrEmployeeProfile, pid)
    profile.safety_induction_status = "completed"
    profile.safety_induction_date = date(2026, 11, 20)
    db.commit()
    r = client.get(url, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert "inline" in r.headers["content-disposition"]


def test_induction_certificate_unknown_record_is_404(client, db):
    hr = make_user(db, "hr.induction2@premnathrail.com", apps=("hr",))
    r = client.get(f"{HR}/employees/profiles/987654/induction-certificate.pdf", headers=hdr(hr))
    assert r.status_code == 404 and "does not exist" in r.text
