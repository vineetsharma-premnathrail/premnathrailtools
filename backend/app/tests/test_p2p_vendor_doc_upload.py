"""Vendor document upload / download hardening: only PDF, JPG, JPEG, PNG, DOCX, XLSX; at most 10 MB each; the
file's contents must match its extension; real 422 messages; downloads take type and name from core.file_headers."""
from itertools import count

import pytest

from app.modules.accounts.models.vendor import Vendor
from app.modules.accounts.models.vendor_document import VendorDocument
from app.modules.main.models.user import User
from app.modules.p2p.routes import vendors as vendor_routes
from app.tests.test_p2p_requests import auth_header

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
PNG = bytes.fromhex("89504e470d0a1a0a") + b"\x00" * 32
JPG = bytes.fromhex("ffd8ffe0") + b"\x00" * 32
ZIP = b"PK\x03\x04" + b"\x00" * 32
_seq = count(1)


@pytest.fixture(autouse=True)
def _storage(monkeypatch):
    """No real SharePoint: record what would be stored."""
    stored = []

    async def fake_upload(site_id, folder, upload_file):
        data = upload_file.file.read()
        stored.append((upload_file.filename, len(data)))
        return {"name": upload_file.filename, "path": f"{folder}/{upload_file.filename}", "webUrl": "https://files.example/x", "size": len(data)}

    async def fake_download(site_id, path):
        return PDF, "application/octet-stream"

    monkeypatch.setattr(vendor_routes, "upload_file_to_sharepoint", fake_upload)
    monkeypatch.setattr(vendor_routes, "download_file_content", fake_download)
    monkeypatch.setattr(vendor_routes.settings, "SHAREPOINT_SITE_ID", "test-site")
    return stored


@pytest.fixture
def vendor(db):
    n = next(_seq)
    v = Vendor(code=f"V-DOC{n}", name=f"Doc vendor {n}", status="active", gst_registration_type="unregistered")
    db.add(v)
    db.commit()
    return v


def _user(db, grants=None, role="user"):
    n = next(_seq)
    u = User(email=f"vdoc{n}@premnathrail.com", name=f"vdoc{n}", role=role, is_active=True, assigned_apps=[],
             granular_permissions=list(grants or []))
    db.add(u)
    db.commit()
    return u


def _upload(client, user, vendor, files, doc_type="gst_certificate"):
    return client.post(f"/api/v1/p2p/vendors/{vendor.id}/documents", data={"doc_type": doc_type},
                       files=[("files", f) for f in files], headers=auth_header(user))


@pytest.mark.parametrize("name,body", [("gst.pdf", PDF), ("scan.png", PNG), ("scan.JPG", JPG), ("scan.jpeg", JPG),
                                       ("letter.docx", ZIP), ("sheet.xlsx", ZIP)])
def test_allowed_files_are_stored(client, db, vendor, _storage, name, body):
    r = _upload(client, _user(db, role="admin"), vendor, [(name, body, "application/octet-stream")])
    assert r.status_code == 200, r.text
    assert r.json()[0]["file_name"] == name and _storage[-1][0] == name


@pytest.mark.parametrize("name", ["setup.exe", "page.html", "x.svg", "notes.txt", "pack.zip", "macro.xlsm", "noextension"])
def test_other_types_are_refused_with_the_allowed_list(client, db, vendor, _storage, name):
    r = _upload(client, _user(db, role="admin"), vendor, [(name, PDF, "application/pdf")])
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert name in detail and "PDF, JPG, JPEG, PNG, DOCX or XLSX" in detail and "upload again" in detail
    assert _storage == [] and db.query(VendorDocument).count() == 0


def test_file_over_10_mb_is_refused_and_nothing_is_stored(client, db, vendor, _storage):
    big = PDF + b"0" * (10 * 1024 * 1024)
    r = _upload(client, _user(db, role="admin"), vendor, [("ok.pdf", PDF, "application/pdf"), ("big.pdf", big, "application/pdf")])
    assert r.status_code == 422
    assert "big.pdf" in r.json()["detail"] and "10 MB" in r.json()["detail"]
    assert _storage == [] and db.query(VendorDocument).count() == 0  # the good file is not stored either


def test_exactly_10_mb_is_allowed(client, db, vendor):
    body = PDF + b"0" * (10 * 1024 * 1024 - len(PDF))
    assert _upload(client, _user(db, role="admin"), vendor, [("edge.pdf", body, "application/pdf")]).status_code == 200


def test_contents_must_match_the_extension(client, db, vendor, _storage):
    r = _upload(client, _user(db, role="admin"), vendor, [("invoice.pdf", b"MZ\x90\x00 not a pdf at all", "application/pdf")])
    assert r.status_code == 422 and "not a real .pdf file" in r.json()["detail"]
    r = _upload(client, _user(db, role="admin"), vendor, [("empty.png", b"", "image/png")])
    assert r.status_code == 422 and "empty" in r.json()["detail"]
    assert _storage == []


def test_upload_needs_the_vendor_documents_create_grant(client, db, vendor):
    # Vendors > Edit alone is not enough: the Documents feature is customised without Create.
    user = _user(db, ["p2p:vendors:edit", "p2p:vendors.documents:view"])
    r = _upload(client, user, vendor, [("gst.pdf", PDF, "application/pdf")])
    assert r.status_code == 403
    assert _upload(client, _user(db, ["p2p:vendors.documents:create", "p2p:vendors:edit"]), vendor,
                   [("gst.pdf", PDF, "application/pdf")]).status_code == 200


def test_download_takes_type_and_name_from_the_extension(client, db, vendor):
    admin = _user(db, role="admin")
    doc = VendorDocument(vendor_id=vendor.id, doc_type="other", file_name='evil"\r\nSet-Cookie: x=1.html', sharepoint_path="p/evil.html",
                         mime_type="text/html")
    pdf = VendorDocument(vendor_id=vendor.id, doc_type="gst_certificate", file_name="gst.pdf", sharepoint_path="p/gst.pdf", mime_type="text/html")
    docx = VendorDocument(vendor_id=vendor.id, doc_type="other", file_name="letter.docx", sharepoint_path="p/l.docx")
    db.add_all([doc, pdf, docx])
    db.commit()
    base = f"/api/v1/p2p/vendors/{vendor.id}/documents"
    r = client.get(f"{base}/{doc.id}/content", headers=auth_header(admin))
    assert r.status_code == 200
    assert "\r" not in r.headers["content-disposition"] and "\n" not in r.headers["content-disposition"]
    assert r.headers["content-type"].startswith("text/plain")  # a page is only ever shown as text, never run
    r = client.get(f"{base}/{pdf.id}/content", headers=auth_header(admin))
    assert r.headers["content-type"].startswith("application/pdf")  # the stored (wrong) text/html type is ignored
    assert r.headers["content-disposition"].startswith("inline") and "gst.pdf" in r.headers["content-disposition"]
    assert r.headers["x-content-type-options"] == "nosniff"
    r = client.get(f"{base}/{docx.id}/content", headers=auth_header(admin))
    assert r.headers["content-disposition"].startswith("attachment")


def test_download_of_another_vendors_document_is_not_found(client, db, vendor):
    other = Vendor(code="V-DOC-OTHER", name="Other vendor", status="active", gst_registration_type="unregistered")
    db.add(other)
    db.commit()
    doc = VendorDocument(vendor_id=other.id, doc_type="other", file_name="a.pdf", sharepoint_path="p/a.pdf")
    db.add(doc)
    db.commit()
    r = client.get(f"/api/v1/p2p/vendors/{vendor.id}/documents/{doc.id}/content", headers=auth_header(_user(db, role="admin")))
    assert r.status_code == 404
