"""PT-2026-12-08-1 (white-hat, authorised): file upload / download abuse (rows A9 + A16).

In-memory SQLite and faked SharePoint/Graph only: no server, no network, no real data.
Tests marked xfail(strict=True) demonstrate an open finding (PT-INP-nn); they start to
pass (and therefore fail loudly as XPASS) once the finding is fixed.
"""
import io
from types import SimpleNamespace

import pytest
from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.responses import Response

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.core.file_headers import content_disposition
from app.middleware.owasp import _apply_security_headers
from app.modules.crm.models.document import CrmDocument
from app.modules.main.models.user import User
from app.utils.sharepoint import (
    _validate_uploaded_file, sanitize_folder_name, validate_upload_metadata,
)

CRM_DOCS = "/api/v1/crm/documents"
SR_API = "/api/v1/erp/service-requests"
GB = 1024 ** 3


# ── guard rails: no outbound network and no write outside the in-memory DB ──────
@pytest.fixture(autouse=True)
def _pt_local_db_guard(monkeypatch, db):
    """basis_log (403 / 500 logs) and the Idempotency-Key middleware open their OWN session, which
    would otherwise use DATABASE_URL from .env (the developer's real database). Point both at this
    test's in-memory database, refuse the configured SessionLocal, and refuse outbound HTTP."""
    import httpx as _httpx
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    def no_network(*_a, **_k):
        raise RuntimeError("PT tests must not open network connections")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    monkeypatch.setattr(_httpx.HTTPTransport, "handle_request", no_network)
    monkeypatch.setattr(_httpx.AsyncHTTPTransport, "handle_async_request", no_network)
    yield


def _user(db, email, role="user", apps=("crm",), scopes=None):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, assigned_apps=list(apps),
             data_access_scopes=scopes)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


# ─────────────────────────────── uploads: name / type / size ───────────────────────────────

def _upload(name, ctype, data):
    return SimpleNamespace(filename=name, content_type=ctype, file=io.BytesIO(data))


@pytest.mark.parametrize("name,ctype,data", [
    ("invoice.pdf", "application/pdf", b"<html><script>alert(1)</script></html>"),          # extension vs content
    ("photo.png", "image/png", b"GIF89a....<svg onload=alert(1)>"),                          # wrong magic
    ("offer.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"MZ\x90\x00exe"),
    ("noext", "application/pdf", b"<html>not a pdf</html>"),                                   # no extension, claimed type
])
def test_pt_upload_content_must_match_its_extension(name, ctype, data):
    with pytest.raises(Exception) as exc:
        _validate_uploaded_file(_upload(name, ctype, data))
    assert getattr(exc.value, "status_code", None) == 400


def test_pt_upload_polyglot_pdf_header_is_served_as_pdf_never_html():
    """A real PDF header followed by HTML passes the signature check (by design). What matters is
    the way out: it is served as application/pdf with nosniff, never as text/html."""
    poly = b"%PDF-1.4\n<html><script>alert(document.domain)</script></html>"
    assert _validate_uploaded_file(_upload("poly.pdf", "text/html", poly)) == len(poly)
    h = MutableHeaders({"content-type": "text/html", "content-disposition": content_disposition("poly.pdf")})
    _apply_security_headers(_req("/api/v1/x/1/content"), SimpleNamespace(headers=h))
    assert h["content-type"] == "application/pdf"
    assert h["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("size,status", [(0, 400), (-5, 400), (100 * GB + 1, 413)])
def test_pt_direct_upload_metadata_rejects_zero_negative_and_oversize(size, status):
    with pytest.raises(Exception) as exc:
        validate_upload_metadata("drawing.pdf", size, "application/pdf")
    assert exc.value.status_code == status


@pytest.mark.parametrize("raw", ["..", "../../etc/passwd", "..\\..\\win.ini", "a/../b", "/abs/path", "C:\\x\\y"])
def test_pt_path_segments_cannot_climb_folders(raw):
    clean = sanitize_folder_name(raw)
    assert "/" not in clean and "\\" not in clean and clean not in (".", "..")


@pytest.mark.xfail(strict=True, reason="PT-INP-05 bidi override characters (U+202E) are kept in stored and served file names")
@pytest.mark.parametrize("raw", ["invoice\u202efdp.exe", "report\u2066\u2069.pdf", "a\u200b.pdf"])
def test_pt_bidi_and_invisible_characters_are_removed_from_file_names(raw):
    """'invoice<RLO>fdp.exe' is shown to colleagues as 'invoiceexe.pdf': a program dressed as a PDF.
    Both the stored name (sanitize_folder_name) and the download name must drop these characters."""
    stored = sanitize_folder_name(raw)
    header = content_disposition(raw)
    for ch in ("\u202e", "\u2066", "\u2069", "\u200b"):
        assert ch not in stored
        assert "%E2%80%AE" not in header and "%E2%81%A6" not in header and "%E2%80%8B" not in header


# ─────────────────────────────── downloads through the real middleware ───────────────────────────────

def _req(path):
    return Request({"type": "http", "method": "GET", "path": path, "headers": [], "query_string": b""})


@pytest.fixture
def crm_download(db, monkeypatch):
    """An admin and a CRM document whose stored bytes are an HTML page with script."""
    from app.modules.crm.routes import documents as routes

    async def fake_download(site_id, path):
        return b"<html><body><script>alert(document.cookie)</script></body></html>", "text/html"

    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "test-site")
    monkeypatch.setattr(routes, "download_file_content", fake_download)
    admin = _user(db, "pt.admin@premnathrail.com", role="admin")

    def make(name, mime="text/html"):
        doc = CrmDocument(related_module="inquiry", related_id=1, folder_type="client", file_name=name,
                          file_path=f"p/{name}", sharepoint_path=f"p/{name}", mime_type=mime, created_by_id=admin.id)
        db.add(doc)
        db.commit()
        return doc.id

    return admin, make


SCRIPTY = ("text/html", "application/xhtml+xml", "image/svg+xml", "application/xml", "text/xml",
           "application/javascript", "text/javascript")


@pytest.mark.parametrize("name", [
    "page.html", "PAGE.HTM", "drawing.svg", "feed.xml", "app.js", "report.pdf.html", "trailing.html.",
    "x.xhtml", "macro.hta", "noext", "evil.html;.pdf", 'quote".html', "tab\t.html",
])
def test_pt_stored_html_like_files_never_come_back_as_active_content(client, crm_download, name):
    admin, make = crm_download
    r = client.get(f"{CRM_DOCS}/{make(name)}/content", headers=_auth(admin))
    assert r.status_code == 200, r.text[:200]
    ctype = r.headers["content-type"].split(";")[0].strip().lower()
    assert ctype not in SCRIPTY, (name, ctype)
    assert r.headers["x-content-type-options"] == "nosniff"
    if ctype != "application/pdf":  # PDFs are not sandboxed (the browser PDF viewer refuses to run sandboxed)
        assert "sandbox" in r.headers["content-security-policy"]
    disp = r.headers.get("content-disposition", "")
    if disp.lower().startswith("inline"):
        assert ctype in ("text/plain", "application/pdf", "text/csv") or ctype.startswith(("image/", "video/", "audio/"))


@pytest.mark.parametrize("name,inline", [("drawing.pdf", True), ("photo.JPG", True), ("BOM.xlsx", False),
                                         ("setup.exe", False), ("plate.dwg", False)])
def test_pt_inline_only_for_viewable_types(client, crm_download, name, inline):
    admin, make = crm_download
    r = client.get(f"{CRM_DOCS}/{make(name)}/content", headers=_auth(admin))
    disp = r.headers["content-disposition"].lower()
    assert disp.startswith("inline") is inline, (name, disp)


def test_pt_stored_text_html_type_with_raw_filename_header_is_neutralised():
    """Routes such as erp/service_requests.py:1228 return the uploader's stored content type and a raw
    filename header; the middleware must still decide the type from the extension."""
    resp = Response(b"<script>1</script>", media_type="text/html",
                    headers={"Content-Disposition": 'inline; filename="x.html"'})
    _apply_security_headers(_req("/api/v1/erp/service-requests/1/attachments/1/content"), resp)
    assert resp.headers["content-type"].startswith("text/plain")
    assert "sandbox" in resp.headers["content-security-policy"]


@pytest.fixture
def sr_attachment(client, db, monkeypatch):
    from app.modules.erp.models.project import Project
    from app.modules.erp.models.service_request_attachment import ServiceRequestAttachment
    from app.modules.erp.routes import service_requests as routes

    async def fake_download(site_id, path):
        return b"%PDF-1.4 tiny", "application/pdf"

    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "test-site")
    monkeypatch.setattr(routes, "download_file_content", fake_download)
    u = _user(db, "pt.sr@premnathrail.com", apps=("erp",))
    u.erp_permissions = ["sr_create", "sr_edit"]
    db.commit()
    p = Project(serial_number="PT-SR-1", model_name="RRV")
    db.add(p)
    db.commit()
    r = client.post(SR_API, json={"project_id": p.id, "issue_title": "Leak", "service_type": "repair_breakdown"},
                    headers=_auth(u))
    assert r.status_code == 201, r.text
    sr_id = r.json()["id"]

    def make(name):
        att = ServiceRequestAttachment(service_request_id=sr_id, filename=name, content_type="application/pdf",
                                       sharepoint_path=f"x/{name}")
        db.add(att)
        db.commit()
        return f"{SR_API}/{sr_id}/attachments/{att.id}/content"

    return u, make


@pytest.mark.xfail(strict=True, reason="PT-INP-06 non-Latin file name breaks raw Content-Disposition header (500 on preview)")
def test_pt_unicode_attachment_name_can_still_be_opened(client, sr_attachment):
    """SharePoint keeps a Hindi / accented file name; routes that write it raw into the header fail
    with UnicodeEncodeError (Starlette encodes headers as latin-1), so the file can never be opened."""
    u, make = sr_attachment
    try:
        r = client.get(make("सेवा रिपोर्ट.pdf"), headers=_auth(u))
    except UnicodeEncodeError:
        pytest.fail("UnicodeEncodeError while building the download header")
    assert r.status_code == 200


def test_pt_ascii_attachment_name_opens(client, sr_attachment):
    u, make = sr_attachment
    r = client.get(make("service report.pdf"), headers=_auth(u))
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")


def test_pt_other_users_crm_document_by_id_is_refused(client, db, crm_download):
    """Horizontal check on the file route: a signed-in user without CRM cannot read a CRM file by id."""
    admin, make = crm_download
    doc_id = make("secret.pdf", "application/pdf")
    outsider = _user(db, "pt.outsider@premnathrail.com", apps=("hr",))
    r = client.get(f"{CRM_DOCS}/{doc_id}/content", headers=_auth(outsider))
    assert r.status_code in (403, 404)
    assert b"script" not in r.content


# ─────────────────────────────── direct-to-SharePoint upload tickets ───────────────────────────────

@pytest.fixture
def graph(monkeypatch):
    """In-memory SharePoint drive: items by id. Nothing leaves the process."""
    state = {"items": {}, "deleted": [], "sessions": []}

    async def create_upload_session(site_id, folder_path, filename):
        state["sessions"].append((folder_path, filename))
        return {"upload_url": f"https://sp.invalid/upload/{len(state['sessions'])}", "expires_at": None}

    async def get_drive_item(site_id, item_id):
        return state["items"][item_id]

    async def read_item_head(site_id, item_id, length=16):
        return state["items"][item_id]["_head"][:length]

    async def delete_drive_item(site_id, item_id):
        state["deleted"].append(item_id)

    import app.modules.crm.routes.documents as routes
    import app.utils.sharepoint as sp
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    monkeypatch.setattr(routes, "create_upload_session", create_upload_session)
    monkeypatch.setattr(sp, "get_drive_item", get_drive_item)
    monkeypatch.setattr(sp, "read_item_head", read_item_head)
    monkeypatch.setattr(sp, "delete_drive_item", delete_drive_item)
    return state


@pytest.fixture
def inquiry(db):
    from app.modules.crm.models.inquiry import Inquiry
    from app.modules.crm.models.organization import Organization
    org = Organization(name="PT Upload Org", org_type="Customer")
    db.add(org)
    db.flush()
    inq = Inquiry(universal_id="INQ-PT-0001", org_id=org.id, lead_source="Direct")
    db.add(inq)
    db.commit()
    return inq


def _crm_editor(db, email):
    return _user(db, email, scopes={"crm": "organization", "crm:edit": "organization"})


def _start(client, user, inq, size=10 * 1024 * 1024):
    body = {"related_module": "inquiry", "related_id": inq.id, "universal_id": inq.universal_id,
            "file_name": "GA drawing.pdf", "file_size": size, "content_type": "application/pdf"}
    r = client.post(f"{CRM_DOCS}/upload-session", json=body, headers=_auth(user))
    assert r.status_code == 200, r.text
    return r.json()


def _complete(client, user, token, item_id):
    return client.post(f"{CRM_DOCS}/complete-upload",
                       json={"upload_token": token, "drive_item_id": item_id, "folder_type": "inquiry"},
                       headers=_auth(user))


@pytest.mark.xfail(strict=True, reason="PT-INP-01 complete-upload deletes any SharePoint item id the caller names")
def test_pt_complete_upload_never_deletes_a_file_outside_the_session_folder(client, db, graph, inquiry):
    """The caller supplies drive_item_id. When the item is not in the session's folder the portal
    'rejects and removes' it with the app-only Graph token, so a CRM user can delete ANY file in the
    portal's SharePoint site (HR papers, Tally PO PDFs, released drawings) once they know its id."""
    attacker = _crm_editor(db, "pt.attacker@premnathrail.com")
    ticket = _start(client, attacker, inquiry)
    graph["items"]["VICTIM"] = {"id": "VICTIM", "name": "Offer letter.pdf", "size": 1234, "webUrl": None,
                                "parentReference": {"path": "/drive/root:/HR-media/someone/documents"},
                                "_head": b"%PDF-1.7 ......."}
    r = _complete(client, attacker, ticket["upload_token"], "VICTIM")
    assert r.status_code == 400
    assert "VICTIM" not in graph["deleted"], "the portal deleted a file that was never part of this upload"


@pytest.mark.xfail(strict=True, reason="PT-INP-07 a direct-upload ticket can be replayed: the same file is recorded again")
def test_pt_upload_ticket_is_single_use(client, db, graph, inquiry):
    user = _crm_editor(db, "pt.replay@premnathrail.com")
    ticket = _start(client, user, inquiry)
    folder, name = graph["sessions"][0]
    graph["items"]["ITEM1"] = {"id": "ITEM1", "name": name, "size": 10 * 1024 * 1024, "webUrl": None,
                               "parentReference": {"path": f"/drive/root:/{folder}"}, "_head": b"%PDF-1.7 ......."}
    assert _complete(client, user, ticket["upload_token"], "ITEM1").status_code == 200
    again = _complete(client, user, ticket["upload_token"], "ITEM1")
    assert again.status_code in (400, 409)
    assert db.query(CrmDocument).filter(CrmDocument.sharepoint_path == f"{folder}/{name}").count() == 1


def test_pt_upload_ticket_cannot_be_forged_or_reused_by_another_user(client, db, graph, inquiry):
    alice = _crm_editor(db, "pt.alice@premnathrail.com")
    bob = _crm_editor(db, "pt.bob@premnathrail.com")
    ticket = _start(client, alice, inquiry)
    folder, name = graph["sessions"][0]
    graph["items"]["ITEM1"] = {"id": "ITEM1", "name": name, "size": 10 * 1024 * 1024, "webUrl": None,
                               "parentReference": {"path": f"/drive/root:/{folder}"}, "_head": b"%PDF-1.7 ......."}
    assert _complete(client, bob, ticket["upload_token"], "ITEM1").status_code == 403
    # A ticket signed with the wrong key / for another purpose is refused.
    forged_share = create_access_token({"sub": str(alice.id), "purpose": "direct_upload", "folder": folder,
                                        "file_name": name, "file_size": 1, "user_id": alice.id})
    assert _complete(client, alice, forged_share, "ITEM1").status_code == 400
    # A real ticket whose folder was edited no longer verifies (signature).
    parts = ticket["upload_token"].split(".")
    tampered = ".".join([parts[0], parts[1][:-2] + ("AA" if parts[1][-2:] != "AA" else "BB"), parts[2]])
    assert _complete(client, alice, tampered, "ITEM1").status_code == 400
    assert graph["deleted"] == []
