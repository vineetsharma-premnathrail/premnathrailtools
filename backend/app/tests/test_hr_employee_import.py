"""HR › Employees › Import from Excel (routes/employee_import.py): the template carries the form's
columns and the masters, preview checks every row the way a normal save does and saves nothing, and
commit saves only the valid rows through the Add Employee service and skips the rest. Employee ID is
required (no automatic WF- number since 2026-12-04).
Every name, number and email here is made up."""
import io
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook

from app.main import app
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.routes import employee_import as import_routes
from app.tests.test_cov_hr_support import HR, hdr, make_branch, make_dept, make_profile, make_shift, make_user

BASE = f"{HR}/employees/import"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture(autouse=True)
def _mounted():
    """Until main.py registers the router, mount it ahead of /hr/employees/{user_id} for these tests."""
    paths = {getattr(r, "path", "") for r in app.router.routes}
    if f"/api/v1{import_routes.router.prefix}/template" in paths:
        yield
        return
    before = list(app.router.routes)
    app.include_router(import_routes.router, prefix="/api/v1")
    added = [r for r in app.router.routes if r not in before]
    app.router.routes[:] = added + before
    yield
    app.router.routes[:] = before


@pytest.fixture
def org(db):
    p1 = make_branch(db, "P1", name="Main Plant")
    p2 = make_branch(db, "P2", name="North Plant")
    prod = make_dept(db, "PRD", "Production", branch_id=p1.id)
    north = make_dept(db, "NST", "North Stores", branch_id=p2.id)
    shift = make_shift(db, "GEN", branch_id=p1.id)
    hr = make_user(db, "hr.import@premnathrail.com", apps=("hr",))
    mgr = make_user(db, "floor.manager@premnathrail.com", apps=("hr",), branch_id=p1.id)
    make_profile(db, mgr, employee_code="MGR-01", worker_type="office")
    return {"p1": p1, "p2": p2, "prod": prod, "north": north, "shift": shift, "hr": hr, "mgr": mgr}


def _factory_row(name, **over):
    row = {
        "Employee ID": "E-" + name.upper().replace(" ", "-"), "Full Name": name, "Worker Category": "Factory / workshop", "Date of Joining": "01-11-2026",
        "Plant / Site": "Main Plant", "Department": "Production", "Reporting Manager / Supervisor": "MGR-01",
        "Mobile Number": "9876543210", "Father's Name": "Sample Father",
        "Date of Birth": "15-06-1995", "Emergency Contact Name": "Sample Spouse",
        "Emergency Contact Relationship": "Spouse", "Emergency Contact Phone": "9876500000",
        "PAN": "ABCDE1234F", "Aadhaar (last 4)": "0123",
    }
    row.update(over)
    return row


def _xlsx(rows: list[dict]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Employees"
    headers = list({k: None for r in rows for k in r})
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h) for h in headers])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _post(client, user, what, rows):
    return client.post(f"{BASE}/{what}", files={"file": ("employees.xlsx", _xlsx(rows), XLSX)}, headers=hdr(user))


def _workers(db):
    db.expire_all()
    return db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id.is_(None)).all()


def test_template_has_the_form_columns_and_the_masters(client, db, org):
    r = client.get(f"{BASE}/template", headers=hdr(org["hr"]))
    assert r.status_code == 200, r.text
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Employees", "Instructions"]
    headers = [c.value for c in wb["Employees"][1]]
    assert "Full Name *" in headers and "Worker Category *" in headers and "Date of Joining *" in headers
    assert "Father's Name" in headers and "Reporting Manager / Supervisor" in headers
    assert "Designation" in headers  # asked again on the form (owner, 2026-12-12)
    for gone in ("Work Location", "Portal Access", "Documents", "Last Working Day"):
        assert gone not in headers and f"{gone} *" not in headers
    assert "Work Email" in headers  # 2026-12-04
    # PF / ESIC Applicable not asked (owner, 2026-12-04): HR just fills UAN / ESIC number when it applies.
    assert "PF Applicable" not in headers and "ESIC Applicable" not in headers
    assert "UAN / PF Number" in headers and "ESIC Number" in headers
    text = " ".join(str(c.value) for row in wb["Instructions"].iter_rows() for c in row if c.value)
    for gone in ("Probation Status", "Probation End Date", "Contract Start Date", "Contract End Date", "Shift",
                 "Induction", "Induction Date", "Medical Clearance", "Clearance Date", "HR Internal Notes"):
        assert gone not in headers and f"{gone} *" not in headers  # owner, 2026-12-07
    for expected in ("Main Plant", "North Stores", "Pantry", "Trainee / Apprentice", "DD-MM-YYYY"):
        assert expected in text


def test_preview_flags_missing_field_and_department_of_another_plant_and_saves_nothing(client, db, org):
    rows = [
        _factory_row("Sample Fitter"),
        _factory_row("Sample Welder", **{"Father's Name": None}),
        _factory_row("Sample Packer", **{"Department": "North Stores"}),
        _factory_row("Sample Helper", **{"Date of Birth": "1995/06/15"}),
    ]
    r = _post(client, org["hr"], "preview", rows)
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["total"], body["ok"], body["errors"], body["created"]) == (4, 1, 3, 0)
    ok, missing, plant, bad_date = body["rows"]
    assert ok["status"] == "ok" and ok["row"] == 2 and ok["worker_type_label"] == "Factory / workshop"
    assert missing["status"] == "error" and "Father's Name" in missing["errors"][0]["message"]
    assert "belongs to plant 'North Plant', not 'Main Plant'" in plant["errors"][0]["message"]
    assert bad_date["errors"][0]["column"] == "Date of Birth" and "DD-MM-YYYY" in bad_date["errors"][0]["message"]
    assert _workers(db) == []


def test_commit_saves_valid_rows_and_skips_bad_ones(client, db, org):
    rows = [
        _factory_row("Sample Fitter"),
        _factory_row("Sample Welder", **{"Father's Name": None}),
        {"Employee ID": "CLK-1", "Full Name": "Sample Clerk", "Worker Category": "Office staff", "Date of Joining": date(2026, 11, 2),
         "Plant / Site": "P1", "Department": "Production", "Mobile Number": 9812345678},
        _factory_row("Sample Twin", **{"Employee ID": "SAME-1"}),
        _factory_row("Sample Twin Two", **{"Employee ID": "same-1"}),
        _factory_row("Sample No Id", **{"Employee ID": None}),
    ]
    r = _post(client, org["hr"], "commit", rows)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 3 and body["errors"] == 3
    by_name = {x["name"]: x for x in body["rows"]}
    assert by_name["Sample Fitter"]["employee_code"] == "E-SAMPLE-FITTER"
    assert by_name["Sample Clerk"]["employee_code"] == "CLK-1"
    assert "Employee ID" in by_name["Sample No Id"]["errors"][0]["message"]
    assert by_name["Sample Twin"]["employee_code"] == "SAME-1"
    assert "row 5" in by_name["Sample Twin Two"]["errors"][0]["message"]
    saved = {p.full_name: p for p in _workers(db)}
    assert set(saved) == {"Sample Fitter", "Sample Clerk", "Sample Twin"}
    fitter = saved["Sample Fitter"]
    assert fitter.reporting_manager_id == org["mgr"].id and fitter.shift_id is None  # Shift is set on the record later
    assert fitter.branch_id == org["p1"].id and fitter.department_id == org["prod"].id
    assert fitter.safety_induction_status == "pending" and fitter.employment_type == "permanent"
    assert fitter.aadhaar_last4 == "0123" and fitter.created_by_id == org["hr"].id
    assert saved["Sample Clerk"].personal_phone == "9812345678"


def test_import_needs_employee_create(client, db, org):
    outsider = make_user(db, "no.hr@premnathrail.com", apps=("crm",))
    assert client.get(f"{BASE}/template", headers=hdr(outsider)).status_code == 403
    assert _post(client, outsider, "commit", [_factory_row("Sample Fitter")]).status_code == 403
    assert _workers(db) == []


def test_wrong_file_type_gives_the_reason(client, db, org):
    r = client.post(f"{BASE}/preview", files={"file": ("employees.csv", b"Full Name\nX\n", "text/csv")}, headers=hdr(org["hr"]))
    assert r.status_code == 422 and "Excel file (.xlsx)" in r.json()["detail"]


def test_no_contractor_columns_and_removed_columns_ignored(client, db, org):
    """No contractor columns / Contract labour (owner, 2026-12-04). Shift, Induction and the other columns
    removed on 2026-12-07 are not in the template; an older sheet that still has them gets them listed as
    unknown columns and ignored, and a factory row without a shift still saves."""
    r = client.get(f"{BASE}/template", headers=hdr(org["hr"]))
    wb = load_workbook(io.BytesIO(r.content))
    ws = wb["Employees"]
    headers = [c.value for c in ws[1]]
    assert not [h for h in headers if "Contractor" in str(h) or "Work Order" in str(h)]
    text = " ".join(str(c.value) for row in wb["Instructions"].iter_rows() for c in row if c.value)
    assert "Contract labour" not in text

    rows = [_factory_row("Sample Fitter", **{"Shift": "GEN", "Induction": "Completed"}),
            _factory_row("Sample Labour", **{"Worker Category": "Contract labour"})]
    body = _post(client, org["hr"], "preview", rows).json()
    fitter, labour = body["rows"]
    assert fitter["status"] == "ok", fitter
    assert set(body["unknown_columns"]) >= {"Shift", "Induction"}
    assert labour["errors"][0]["column"] == "Worker Category"
