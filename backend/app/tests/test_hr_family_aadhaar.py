"""HR employee record: full Aadhaar number (stored, last 4 kept in step, check digit verified) and
family members (relation, name, mobile, DOB, occupation, address, emergency / dependent ticks).
Owner's decisions of 2026-12-03. Every name and number here is made up."""
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.schemas.employee_profile import aadhaar_checksum_ok
from app.tests.test_cov_hr_support import HR, hdr, make_user

WORKERS = f"{HR}/employees/workers"


def _valid_aadhaar(prefix: str = "23456789012") -> str:
    return next(prefix + d for d in "0123456789" if aadhaar_checksum_ok(prefix + d))


def _create(client, hr, **extra):
    body = {"full_name": "Sample Worker", "worker_type": "factory", "is_draft": True, **extra}
    return client.post(WORKERS, json=body, headers=hdr(hr))


def test_full_aadhaar_is_saved_with_last4_and_returned(client, db):
    hr = make_user(db, "hr.family@premnathrail.com", apps=("hr",))
    number = _valid_aadhaar()
    r = _create(client, hr, aadhaar_number=f"{number[:4]} {number[4:8]} {number[8:]}")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["aadhaar_number"] == number and body["aadhaar_last4"] == number[-4:]
    p = db.get(HrEmployeeProfile, body["profile_id"])
    assert p.aadhaar_number == number and p.aadhaar_last4 == number[-4:]


def test_aadhaar_with_wrong_check_digit_or_start_is_refused_in_plain_words(client, db):
    hr = make_user(db, "hr.family2@premnathrail.com", apps=("hr",))
    good = _valid_aadhaar()
    typo = good[:-1] + str((int(good[-1]) + 1) % 10)
    r = _create(client, hr, aadhaar_number=typo)
    assert r.status_code == 422 and "typing mistake" in r.text
    r = _create(client, hr, aadhaar_number="123456789012")
    assert r.status_code == 422 and "never starts with 0 or 1" in r.text


def test_family_members_saved_and_emergency_contact_filled(client, db):
    hr = make_user(db, "hr.family3@premnathrail.com", apps=("hr",))
    family = [
        {"relation": "father", "name": "Sample Father", "mobile": "9876500001", "date_of_birth": "1965-04-10",
         "occupation": "Farmer", "is_dependent": True},
        {"relation": "spouse", "name": "Sample Spouse", "mobile": "9876500002", "is_emergency_contact": True},
    ]
    r = _create(client, hr, family_members=family)
    assert r.status_code == 201, r.text
    body = r.json()
    assert [m["name"] for m in body["family_members"]] == ["Sample Father", "Sample Spouse"]
    assert body["family_members"][0]["date_of_birth"] == "1965-04-10" and body["family_members"][0]["is_dependent"] is True
    assert body["emergency_contact_name"] == "Sample Spouse"
    assert body["emergency_contact_phone"] == "9876500002" and body["emergency_contact_relation"] == "Spouse"

    # Replacing the list keeps only what was sent.
    r = client.patch(f"{WORKERS}/{body['profile_id']}", json={"family_members": family[:1]}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    assert [m["name"] for m in r.json()["family_members"]] == ["Sample Father"]


def test_family_member_problems_are_reported_in_plain_words(client, db):
    hr = make_user(db, "hr.family4@premnathrail.com", apps=("hr",))
    two_emergency = [
        {"relation": "father", "name": "A", "is_emergency_contact": True},
        {"relation": "mother", "name": "B", "is_emergency_contact": True},
    ]
    r = _create(client, hr, family_members=two_emergency)
    assert r.status_code == 422 and "Only one family member can be the emergency contact" in r.text
    r = _create(client, hr, family_members=[{"relation": "uncle", "name": "C"}])
    assert r.status_code == 422 and "is not a family relation" in r.text
