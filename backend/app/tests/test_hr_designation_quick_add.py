"""Add Employee form, Designation (owner, 2026-12-12): shown in Employment & Organisation; a standard
name (the CRM contact list) or a typed one is added to HR's designations by name, once."""
from app.modules.hr.models.masters import HrDesignation
from app.modules.hr.services.workforce_rules import FIELDS
from app.tests.test_hr_adms_receiver import _auth, _user

URL = "/api/v1/hr/masters/designations/quick"


def test_designation_is_asked_in_organisation_section():
    rule = next(f for f in FIELDS if f["key"] == "designation_id")
    assert rule["section"] == "organization"
    assert rule.get("visible") != []


def test_quick_add_creates_once_and_reuses_by_name(client, db):
    admin = _user(db, "desig.admin@premnathrail.com", role="admin")
    r1 = client.post(URL, json={"name": "  Production   Manager "}, headers=_auth(admin))
    assert r1.status_code == 201, r1.text
    assert r1.json()["name"] == "Production Manager" and len(r1.json()["code"]) <= 30
    r2 = client.post(URL, json={"name": "production manager"}, headers=_auth(admin))
    assert r2.json()["id"] == r1.json()["id"]
    assert db.query(HrDesignation).filter(HrDesignation.name.ilike("production manager")).count() == 1


def test_long_name_gets_a_short_unique_code(client, db):
    admin = _user(db, "desig.admin2@premnathrail.com", role="admin")
    a = client.post(URL, json={"name": "Assistant General Manager Mechanical Design A"}, headers=_auth(admin)).json()
    b = client.post(URL, json={"name": "Assistant General Manager Mechanical Design B"}, headers=_auth(admin)).json()
    assert a["code"] != b["code"] and max(len(a["code"]), len(b["code"])) <= 30


def test_quick_add_needs_employee_create(client, db):
    u = _user(db, "desig.nobody@premnathrail.com")
    assert client.post(URL, json={"name": "Welder"}, headers=_auth(u)).status_code == 403
