"""2026-12-10 owner: HR › Reports — every register downloads as Word, PDF or Excel, and date-range
attendance reports (attendance only / + overtime, active only / with exited) download in any of the three."""
import io
from datetime import date, time

from openpyxl import load_workbook

from app.modules.hr.models.overtime import HrOvertime
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_hr_safety_time_eval import ME, HR_ATT, _user, org  # noqa: F401 — fixtures
from app.tests.test_hr_time_on_record_ot_roster import _row, worker  # noqa: F401 — fixtures

REP = ["hr:reports:view", "hr:reports:print", "hr:reports:export"]
DL = f"{HR}/registers/reports/download"


def _hr(db, org):
    return _user(db, "rep.hr@premnathrail.com", ME + HR_ATT + REP, branch_id=org["plant"].id)


def _rows(content: bytes) -> list[list]:
    ws = load_workbook(io.BytesIO(content)).worksheets[0]
    return [[c.value for c in r] for r in ws.iter_rows()]


def _params(org, **kw):
    return {"report": "summary", "date_from": "2026-10-01", "date_to": "2026-10-31", "branch_id": org["plant"].id, "fmt": "xlsx", **kw}


def test_summary_with_and_without_overtime(client, db, org, worker):
    _row(db, worker, date(2026, 10, 1), time(9, 0), time(17, 30))
    db.add(HrOvertime(request_no="OT-T-1", profile_id=worker.id, work_date=date(2026, 10, 1), computed_minutes=90,
                      claimed_minutes=90, approved_minutes=90, status="approved", source="hr"))
    db.commit()
    hr = _hr(db, org)
    plain = client.get(DL, params=_params(org), headers=hdr(hr))
    assert plain.status_code == 200, plain.text
    rows = _rows(plain.content)
    head = next(r for r in rows if r and r[0] == "Emp code")
    assert "OT hours" not in head
    mine = next(r for r in rows if r and r[0] == "W100")
    assert mine[1] == "Ramesh Kumar" and mine[head.index("Present")] == "1"

    with_ot = _rows(client.get(DL, params=_params(org, with_ot=True), headers=hdr(hr)).content)
    head = next(r for r in with_ot if r and r[0] == "Emp code")
    mine = next(r for r in with_ot if r and r[0] == "W100")
    assert mine[head.index("OT hours")] == "1.50" and mine[head.index("OT days")] == "1"


def test_exited_employees_only_when_asked(client, db, org, worker):
    worker.employment_status, worker.date_of_exit = "exited", date(2026, 10, 15)
    db.commit()
    hr = _hr(db, org)
    without = _rows(client.get(DL, params=_params(org), headers=hdr(hr)).content)
    assert not any(r and r[0] == "W100" for r in without)
    withx = _rows(client.get(DL, params=_params(org, include_exited=True, report="daywise"), headers=hdr(hr)).content)
    mine = next(r for r in withx if r and r[0] and "W100" in str(r[0]))
    assert mine[-1] in (None, "")  # 31 Oct is after the exit: blank, not absent


def test_pdf_and_word_download_and_bad_range(client, db, org, worker):
    hr = _hr(db, org)
    pdf = client.get(DL, params=_params(org, fmt="pdf", report="daywise", with_ot=True), headers=hdr(hr))
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    docx = client.get(DL, params=_params(org, fmt="docx", report="late"), headers=hdr(hr))
    assert docx.status_code == 200 and docx.content[:2] == b"PK"
    bad = client.get(DL, params=_params(org, date_from="2026-10-31", date_to="2026-10-01"), headers=hdr(hr))
    assert bad.status_code == 400 and "swap" in bad.json()["detail"]


def test_download_needs_export_right(client, db, org):
    viewer = _user(db, "rep.view@premnathrail.com", ME + ["hr:reports:view"], branch_id=org["plant"].id)
    assert client.get(DL, params=_params(org), headers=hdr(viewer)).status_code == 403


def test_register_pdf(client, db, org, worker):
    hr = _hr(db, org)
    r = client.post(f"{HR}/registers", json={"register_type": "form25", "branch_id": org["plant"].id, "year": 2026, "month": 10},
                    headers=hdr(hr)).json()
    pdf = client.get(f"{HR}/registers/{r['id']}/pdf", headers=hdr(hr))
    assert pdf.status_code == 200, pdf.text
    assert pdf.content[:4] == b"%PDF"
