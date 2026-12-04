"""Owner's decisions of 2026-12-04 on the employee record: duplicate Aadhaar refused, Last Working Day
filled automatically on Exited, PF / ESIC applicable flags, work email for HR-only records.
Every name and number here is made up."""
from datetime import date

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.tests.test_cov_hr_support import hdr, make_user
from app.tests.test_hr_family_aadhaar import WORKERS, _create, _valid_aadhaar


def test_duplicate_aadhaar_is_refused_naming_the_first_record(client, db):
    hr = make_user(db, "hr.dupaadhaar@premnathrail.com", apps=("hr",))
    number = _valid_aadhaar()
    r = _create(client, hr, full_name="First Person", employee_code="9001", aadhaar_number=number)
    assert r.status_code == 201, r.text
    first_id = r.json()["profile_id"]
    r = _create(client, hr, full_name="Second Person", employee_code="9002", aadhaar_number=f"{number[:4]} {number[4:8]} {number[8:]}")
    assert r.status_code == 409, r.text
    assert "First Person" in r.text and "9001" in r.text and number[-4:] in r.text and number[:8] not in r.text
    # Saving the first record again with its own number is fine.
    r = client.patch(f"{WORKERS}/{first_id}", json={"aadhaar_number": number}, headers=hdr(hr))
    assert r.status_code == 200, r.text


def test_exited_without_date_gets_today(client, db):
    hr = make_user(db, "hr.exitdate@premnathrail.com", apps=("hr",))
    r = _create(client, hr, full_name="Leaving Person", employee_code="9003")
    pid = r.json()["profile_id"]
    r = client.patch(f"{WORKERS}/{pid}", json={"employment_status": "exited", "exit_reason": "Resigned", "is_draft": True}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(HrEmployeeProfile, pid).date_of_exit == date.today()


def test_pf_esic_flags_and_work_email_saved(client, db):
    hr = make_user(db, "hr.pfesic@premnathrail.com", apps=("hr",))
    r = _create(client, hr, full_name="Covered Person", employee_code="9004", pf_applicable=True, esic_applicable=False,
                work_email=" Covered.Person@Premnathrail.com ")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["pf_applicable"] is True and body["esic_applicable"] is False
    assert body["work_email"] == "covered.person@premnathrail.com"
    p = db.get(HrEmployeeProfile, body["profile_id"])
    assert p.user_id is None  # a work email never creates or links a login
    r = _create(client, hr, full_name="Bad Email", employee_code="9005", work_email="not-an-email")
    assert r.status_code == 422 and "not a valid email" in r.text
