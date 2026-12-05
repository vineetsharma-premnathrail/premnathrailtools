"""HR travel requests: departure / return time (owner #22) and attached
files - tickets, bookings, approval letters (owner #23). 2026-12-04."""
import pytest

from app.core.config import settings
from app.modules.hr.models.travel import HrTravelAttachment
from app.modules.hr.routes import travel as travel_routes
from app.tests.test_cov_hr_support import HR, hdr, make_branch, make_user

T = f"{HR}/travel"


@pytest.fixture
def org(db):
    plant = make_branch(db, "P1")
    mgr = make_user(db, "travel.manager@premnathrail.com", branch_id=plant.id)
    emp = make_user(db, "travel.engineer@premnathrail.com", branch_id=plant.id, reporting_manager_id=mgr.id)
    # Not on the HR team (users with the hr app and no HR grants count as HR team).
    other = make_user(db, "travel.other@premnathrail.com", apps=("store",), branch_id=plant.id, reporting_manager_id=mgr.id)
    return {"plant": plant, "mgr": mgr, "emp": emp, "other": other}


def _trip(**over):
    body = {"purpose": "Commissioning at site", "from_city": "Delhi", "to_city": "Mumbai",
            "depart_date": "2030-01-10", "depart_time": "06:45", "return_date": "2030-01-12",
            "return_time": "21:30", "travel_mode": "air"}
    body.update(over)
    return body


@pytest.fixture
def fake_sharepoint(monkeypatch):
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "fake-site-id")
    store: dict[str, bytes] = {}

    async def fake_upload(site_id, folder, upload_file):
        upload_file.file.seek(0)
        path = f"{folder}/{upload_file.filename}"
        store[path] = upload_file.file.read()
        return {"path": path, "webUrl": f"https://sharepoint.example/{upload_file.filename}", "name": upload_file.filename}

    async def fake_download(site_id, path):
        return store[path], "application/pdf"

    async def fake_delete(site_id, path):
        store.pop(path, None)

    monkeypatch.setattr(travel_routes, "upload_file_to_sharepoint", fake_upload)
    monkeypatch.setattr(travel_routes, "download_file_content", fake_download)
    monkeypatch.setattr(travel_routes, "delete_file_from_sharepoint", fake_delete)
    return store


def test_travel_request_keeps_departure_and_return_time(client, org):
    emp, mgr = org["emp"], org["mgr"]
    r = client.post(T, json=_trip(), headers=hdr(emp))
    assert r.status_code == 201, r.text
    tr = r.json()
    assert tr["depart_time"] == "06:45:00" and tr["return_time"] == "21:30:00"

    # The approver sees the times too.
    rows = client.get(f"{T}/approvals", headers=hdr(mgr)).json()
    assert [(x["id"], x["depart_time"]) for x in rows] == [(tr["id"], "06:45:00")]

    # Times are optional, and editable while pending.
    r = client.patch(f"{T}/{tr['id']}", json={"depart_time": "08:00"}, headers=hdr(emp))
    assert r.status_code == 200 and r.json()["depart_time"] == "08:00:00"
    r = client.post(T, json=_trip(depart_time=None, return_time=None, to_city="Pune"), headers=hdr(emp))
    assert r.status_code == 201 and r.json()["depart_time"] is None


def test_same_day_return_time_must_be_after_departure(client, org):
    r = client.post(T, json=_trip(return_date="2030-01-10", depart_time="18:00", return_time="09:00"),
                    headers=hdr(org["emp"]))
    assert r.status_code == 400 and "not after the departure time" in r.json()["detail"]
    r = client.post(T, json=_trip(return_date=None, return_time="09:00"), headers=hdr(org["emp"]))
    assert r.status_code == 400 and "without a return date" in r.json()["detail"]


def test_attach_view_and_delete_travel_files(client, db, org, fake_sharepoint):
    emp, mgr, other = org["emp"], org["mgr"], org["other"]
    tr = client.post(T, json=_trip(), headers=hdr(emp)).json()
    assert tr["can_attach"] is True and tr["attachments"] == []

    files = [("files", ("ticket.pdf", b"%PDF-1.4 ticket", "application/pdf")),
             ("files", ("hotel.pdf", b"%PDF-1.4 hotel", "application/pdf"))]
    r = client.post(f"{T}/{tr['id']}/attachments", files=files, data={"doc_type": "ticket"}, headers=hdr(emp))
    assert r.status_code == 201, r.text
    atts = r.json()["attachments"]
    assert [a["filename"] for a in atts] == ["ticket.pdf", "hotel.pdf"]
    assert all(a["doc_type"] == "ticket" and a["can_delete"] for a in atts)

    # The approver can open a file; a colleague outside HR cannot.
    first = atts[0]["id"]
    r = client.get(f"{T}/{tr['id']}/attachments/{first}", headers=hdr(mgr))
    assert r.status_code == 200 and r.content == b"%PDF-1.4 ticket"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert client.get(f"{T}/{tr['id']}/attachments/{first}", headers=hdr(other)).status_code == 403

    # Nobody else may add files or delete the uploader's file.
    r = client.post(f"{T}/{tr['id']}/attachments", files=[("files", ("x.pdf", b"%PDF-1.4", "application/pdf"))],
                    headers=hdr(other))
    assert r.status_code == 403
    assert client.delete(f"{T}/{tr['id']}/attachments/{first}", headers=hdr(other)).status_code in (403, 404)

    # Document type is typed (2026-12-05): a blank or over-long type is refused, an empty file too.
    r = client.post(f"{T}/{tr['id']}/attachments", files=[("files", ("x.pdf", b"%PDF", "application/pdf"))],
                    data={"doc_type": "   "}, headers=hdr(emp))
    assert r.status_code == 422 and "Type the document type" in r.json()["detail"]
    r = client.post(f"{T}/{tr['id']}/attachments", files=[("files", ("x.pdf", b"%PDF", "application/pdf"))],
                    data={"doc_type": "x" * 31}, headers=hdr(emp))
    assert r.status_code == 422 and "30 or fewer" in r.json()["detail"]
    r = client.post(f"{T}/{tr['id']}/attachments", files=[("files", ("empty.pdf", b"", "application/pdf"))],
                    headers=hdr(emp))
    assert r.status_code == 400 and "is empty" in r.json()["detail"]

    # The uploader removes a file while the request is pending.
    r = client.delete(f"{T}/{tr['id']}/attachments/{first}", headers=hdr(emp))
    assert r.status_code == 200, r.text
    assert [a["filename"] for a in r.json()["attachments"]] == ["hotel.pdf"]
    assert db.query(HrTravelAttachment).count() == 1


def test_attachment_too_large_is_refused(client, org, fake_sharepoint, monkeypatch):
    monkeypatch.setattr(travel_routes, "MAX_ATTACHMENT_BYTES", 10)
    tr = client.post(T, json=_trip(), headers=hdr(org["emp"])).json()
    r = client.post(f"{T}/{tr['id']}/attachments", files=[("files", ("big.pdf", b"%PDF-1.4 too big", "application/pdf"))],
                    headers=hdr(org["emp"]))
    assert r.status_code == 413 and "at most 10 MB" in r.json()["detail"]
