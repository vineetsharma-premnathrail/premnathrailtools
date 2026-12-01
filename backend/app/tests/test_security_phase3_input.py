"""Security review 2026-11-26, Phase 3 (input handling, files, config):

  INP-2  spreadsheet exports neutralise = + - @ tab CR cells (safe_cell / safe_row)
  INP-3  MOM PDF escapes user text; ReportLab trusts no remote host
  INP-5  SharePoint uploads use conflictBehavior=rename and keep the name SharePoint returns
  INP-6  imports: 10 MB cap, unpacked-size check, rows read only up to MAX_ROWS + 1
  INP-8  hydraulic datasheet_url is http/https only
  INP-9  the unused pdf_service module is gone
  FILE-1 stored files are sent with a sanitised RFC 5987 name and a type chosen from the extension
  LOG-2  exception text of a failed PDF/Excel build is logged, not returned
  LOG-4  Graph response bodies are logged, never returned
  CFG    next.config.ts enforces the low-risk CSP directives and hides X-Powered-By
"""
import asyncio
import io
import logging
import zipfile
from pathlib import Path

import pytest
from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from pydantic import ValidationError

from app.auth.jwt_handler import create_access_token
from app.core.file_headers import content_disposition, file_headers, media_type_for
from app.core.import_limits import MAX_IMPORT_BYTES, check_import_bytes, read_import_upload, row_limit
from app.core.reporting.xlsx import safe_cell, safe_row
from app.core.safe_errors import internal_error
from app.modules.main.models.user import User
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation

REPO = Path(__file__).resolve().parents[3]


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


# ---------------------------------------------------------------- INP-2
@pytest.mark.parametrize("bad", ["=cmd|' /C calc'!A1", "+SUM(1,1)", "-2+3", "@SUM(A1)", "\tTAB", "\rCR"])
def test_safe_cell_prefixes_formula_starts(bad):
    assert safe_cell(bad) == "'" + bad


@pytest.mark.parametrize("ok", ["Hex Bolt", "", "A=B", 12, 3.5, None, -4])
def test_safe_cell_leaves_normal_values(ok):
    assert safe_cell(ok) == ok


def test_safe_row_maps_every_cell():
    assert safe_row(["=1+1", "ok", 5]) == ["'=1+1", "ok", 5]


def test_stock_export_escapes_formula_in_item_name(client, db):
    admin = User(email="p3.admin@premnathrail.com", name="p3admin", role="admin", is_active=True, assigned_apps=["store"])
    db.add_all([admin, StoreLocation(name="Main Store", code="MAIN"),
                StoreItem(item_code="MT-P3-0001", item_name='=HYPERLINK("http://evil","x")', item_type="material",
                          category="Hardware", uom="NOS")])
    db.commit()
    r = client.get("/api/v1/store/stock/export", headers=_hdr(admin))
    assert r.status_code == 200, r.text
    wb = load_workbook(io.BytesIO(r.content))
    values = [c.value for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str)]
    assert not any(v.startswith("=") for v in values if "HYPERLINK" in v)


# ---------------------------------------------------------------- INP-3
def test_mom_pdf_escapes_user_markup_and_trusts_no_host():
    pytest.importorskip("reportlab")
    from reportlab import rl_config
    from app.modules.crm.reports.mom_pdf import build_mom_pdf
    ctx = {
        "org_name": '<img src="http://127.0.0.1:9/x.png"/> Org & Co', "subject": "<b>unclosed", "meeting_date": "01-01-2026",
        "pew_members": [{"name": "<font size=900>A</font>", "designation": "<a href='x'>y"}],
        "client_members": [{"name": "C & D", "designation": None}],
        "activities": [{"observation": "<img src='http://127.0.0.1:9/y'>", "action_plan": "a < b", "responsibility": "<i>x", "target": "&"}],
    }
    out = build_mom_pdf(ctx)  # unescaped markup would raise or make ReportLab fetch the image
    assert out.read(5) == b"%PDF-"
    assert rl_config.trustedSchemes == ["data"] and rl_config.trustedHosts == ["never-matches.invalid"]


# ---------------------------------------------------------------- INP-5 / LOG-4
class _Resp:
    def __init__(self, status, body, text=""):
        self.status_code, self._body, self.text = status, body, text

    def json(self):
        return self._body


def _fake_client(calls, response):
    class _C:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def put(self, url, **kw):
            calls.append(("put", url, kw))
            return response

        async def post(self, url, **kw):
            calls.append(("post", url, kw))
            return response
    return _C


def test_sharepoint_simple_upload_renames_and_stores_returned_name(monkeypatch):
    from app.utils import sharepoint as sp
    calls = []
    monkeypatch.setattr(sp.httpx, "AsyncClient", _fake_client(calls, _Resp(201, {"name": "drawing (1).pdf", "id": "I1", "webUrl": "u"})))

    async def token():
        return "t"
    monkeypatch.setattr(sp, "get_app_graph_token", token)
    out = asyncio.run(sp.upload_bytes_to_sharepoint("site", "Root/Folder", "drawing.pdf", "application/pdf", b"%PDF-1.4 x"))
    assert "conflictBehavior=rename" in calls[0][1]
    assert out["name"] == "drawing (1).pdf" and out["path"] == "Root/Folder/drawing (1).pdf"


def test_sharepoint_large_upload_session_uses_rename(monkeypatch):
    from app.utils import sharepoint as sp
    calls = []
    monkeypatch.setattr(sp.httpx, "AsyncClient", _fake_client(calls, _Resp(200, {"uploadUrl": "https://up"})))

    async def token():
        return "t"
    monkeypatch.setattr(sp, "get_app_graph_token", token)
    asyncio.run(sp._start_large_upload_session("site", "Root", "big.zip"))
    assert calls[0][2]["json"]["item"]["@microsoft.graph.conflictBehavior"] == "rename"


def test_sharepoint_failure_hides_graph_body_but_gives_reason(monkeypatch, caplog):
    from app.utils import sharepoint as sp
    secret = "tenant 11111111-2222-3333-4444-555555555555 request-id abc internal path"
    monkeypatch.setattr(sp.httpx, "AsyncClient", _fake_client([], _Resp(403, {}, text=secret)))

    async def token():
        return "t"
    monkeypatch.setattr(sp, "get_app_graph_token", token)
    with caplog.at_level(logging.WARNING):
        with pytest.raises(HTTPException) as e:
            asyncio.run(sp.upload_bytes_to_sharepoint("site", "Root", "a.pdf", "application/pdf", b"%PDF-1.4 x"))
    assert e.value.status_code == 502
    assert secret not in e.value.detail and "11111111" not in e.value.detail
    assert "permission" in e.value.detail and "IT" in e.value.detail  # real reason + what to do
    assert secret in caplog.text  # the body is in the server log for IT


# ---------------------------------------------------------------- INP-6
def test_import_cap_rejects_over_10mb_with_real_message():
    with pytest.raises(HTTPException) as e:
        check_import_bytes(b"x" * (MAX_IMPORT_BYTES + 1), "stock.csv")
    assert e.value.status_code == 413 and "10 MB" in e.value.detail and "Split" in e.value.detail


def test_import_cap_rejects_xlsx_that_unpacks_hugely():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/sheet.xml", b"0" * (210 * 1024 * 1024))  # compresses to a few hundred KB
    assert len(buf.getvalue()) < MAX_IMPORT_BYTES
    with pytest.raises(HTTPException) as e:
        check_import_bytes(buf.getvalue(), "bomb.xlsx")
    assert e.value.status_code == 413 and "unpacks" in e.value.detail


def test_read_import_upload_stops_at_the_cap():
    class _Up:
        filename = "big.csv"

        def __init__(self, n):
            self.left = n

        async def read(self, size=-1):
            n = min(size, self.left)
            self.left -= n
            return b"a" * n

    with pytest.raises(HTTPException) as e:
        asyncio.run(read_import_upload(_Up(MAX_IMPORT_BYTES + 5)))
    assert e.value.status_code == 413
    assert len(asyncio.run(read_import_upload(_Up(1000)))) == 1000


def test_erp_read_rows_stops_at_max_rows_plus_one():
    from app.modules.erp import importing
    wb = Workbook()
    ws = wb.active
    ws.append(["serial_number"])
    for i in range(importing.MAX_ROWS + 50):
        ws.append([f"S{i}"])
    buf = io.BytesIO()
    wb.save(buf)
    rows = importing.read_rows("m.xlsx", buf.getvalue())
    assert len(rows) == importing.MAX_ROWS + 1 == row_limit(importing.MAX_ROWS) - 1
    with pytest.raises(HTTPException) as e:
        importing.check_rows(rows, ["serial_number"])
    assert e.value.status_code == 422 and "more than" in e.value.detail and "splitting" in e.value.detail


def test_erp_read_rows_csv_stops_at_max_rows_plus_one():
    from app.modules.erp import importing
    text = "serial_number\n" + "\n".join(f"S{i}" for i in range(importing.MAX_ROWS + 50))
    assert len(importing.read_rows("m.csv", text.encode())) == importing.MAX_ROWS + 1


def test_stock_import_route_refuses_over_10mb(client, db):
    admin = User(email="p3.admin2@premnathrail.com", name="p3admin2", role="admin", is_active=True, assigned_apps=["store"])
    db.add(admin)
    db.commit()
    big = b"item_code,warehouse,quantity,reference_number,remarks\n" + b"A,MAIN,1,R,x\n" * 900_000
    assert len(big) > MAX_IMPORT_BYTES
    r = client.post("/api/v1/store/stock/import", files={"file": ("stock.csv", big, "text/csv")}, headers=_hdr(admin))
    assert r.status_code == 413 and "10 MB" in r.json()["detail"]


def test_stock_import_route_denies_user_without_adjustment_create(client, db):
    u = User(email="p3.nogrant@premnathrail.com", name="p3nogrant", role="user", is_active=True)  # no assigned_apps: real deny-by-default
    db.add(u)
    db.commit()
    r = client.post("/api/v1/store/stock/import", files={"file": ("stock.csv", b"item_code\n", "text/csv")}, headers=_hdr(u))
    assert r.status_code == 403


def test_docx_diff_refuses_oversized_document_xml():
    from app.utils import docx_diff
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"<a/>" * (docx_diff.MAX_XML_BYTES // 4 + 10))
    with pytest.raises(ValueError, match="word/document.xml"):
        docx_diff._check_size(buf.getvalue())


# ---------------------------------------------------------------- INP-8
@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,<script>1</script>", "ftp://x.com/a", "//evil.com/a", "not a url"])
def test_hydraulic_datasheet_url_rejects_non_web_links(url):
    from app.modules.hydraulic.schemas.component import HydComponentCreate, HydComponentUpdate
    for model in (HydComponentCreate, HydComponentUpdate):
        kwargs = {"name": "Pump", "category": "pump"} if model is HydComponentCreate else {}
        with pytest.raises(ValidationError) as e:
            model(datasheet_url=url, **kwargs)
        assert "http://" in str(e.value) and "https://" in str(e.value)


def test_hydraulic_datasheet_url_accepts_https_and_blank():
    from app.modules.hydraulic.schemas.component import HydComponentCreate
    assert HydComponentCreate(name="P", category="pump", datasheet_url=" https://a.com/d.pdf ").datasheet_url == "https://a.com/d.pdf"
    assert HydComponentCreate(name="P", category="pump", datasheet_url="").datasheet_url is None
    assert HydComponentCreate(name="P", category="pump").datasheet_url is None


# ---------------------------------------------------------------- INP-9
def test_pdf_service_module_removed():
    assert not (REPO / "backend" / "app" / "services" / "pdf_service.py").exists()


# ---------------------------------------------------------------- FILE-1
def test_content_disposition_strips_header_injection_and_keeps_utf8_name():
    cd = content_disposition('evil"\r\nSet-Cookie: x=1.pdf')
    assert "\r" not in cd and "\n" not in cd and cd.count('"') == 2
    assert cd.startswith("inline;")
    hindi = content_disposition("रिपोर्ट.docx")
    assert hindi.startswith("attachment;") and "filename*=UTF-8''" in hindi and 'filename="file.docx"' in hindi


def test_media_type_comes_from_extension_not_uploader():
    assert media_type_for("page.HTML").startswith("text/plain")
    assert media_type_for("a.svg").startswith("text/plain")
    assert media_type_for("a.pdf") == "application/pdf"
    assert media_type_for("tool.exe") == "application/octet-stream"
    assert media_type_for(None) == "application/octet-stream"


def test_inline_only_for_safe_extensions():
    assert content_disposition("a.pdf").startswith("inline;")
    assert content_disposition("a.xlsx").startswith("attachment;")
    assert content_disposition("a.exe").startswith("attachment;")
    assert file_headers("a.pdf")["X-Content-Type-Options"] == "nosniff"


# ---------------------------------------------------------------- LOG-2
def test_internal_error_logs_exception_and_returns_reference(caplog):
    with caplog.at_level(logging.ERROR, logger="app.errors"):
        err = internal_error("Couldn't build the permit PDF.", RuntimeError("/srv/app/secret/path.py line 9 password=abc"))
    assert err.status_code == 500
    assert "path.py" not in err.detail and "password" not in err.detail
    assert "Couldn't build the permit PDF." in err.detail and "Try again" in err.detail and "Reference " in err.detail
    ref = err.detail.split("Reference ")[1].rstrip(".)")
    assert ref in caplog.text and "path.py" in caplog.text


# ---------------------------------------------------------------- CFG
def test_next_config_enforces_low_risk_csp_and_hides_powered_by():
    cfg = (REPO / "frontend" / "next.config.ts").read_text(encoding="utf-8")
    assert "poweredByHeader: false" in cfg
    for directive in ("object-src 'self' blob:", "base-uri 'self'", "form-action 'self' https://login.microsoftonline.com", "frame-ancestors ${FRAME_ANCESTORS}"):
        assert directive in cfg
    enforced = cfg.split("const ENFORCED_CSP = [", 1)[1].split("].join", 1)[0]
    assert "script-src" not in enforced  # script-src lives in src/proxy.ts (nonce), enforced only with CSP_ENFORCE_SCRIPTS=true
    proxy = (REPO / "frontend" / "src" / "proxy.ts").read_text(encoding="utf-8")
    assert "Content-Security-Policy-Report-Only" in proxy and "CSP_ENFORCE_SCRIPTS" in proxy and "'strict-dynamic'" in proxy


# ---------------------------------------------------------------- INP-6 (remaining routes)
def test_no_import_route_reads_the_whole_upload_unbounded():
    """Every import route reads its upload through read_import_upload (10 MB cap), except the files other sessions own."""
    routes = ["erp/routes/project_import.py", "erp/routes/service_request_import.py", "p2p/routes/vendors.py", "p2p/routes/pr_transfer.py",
              "store/routes/job_work.py", "hr/routes/punches.py", "hr/routes/attendance.py", "store/routes/item_import.py",
              "store/routes/stock_import.py", "crm/routes/bulk_import.py"]
    for rel in routes:
        src = (REPO / "backend" / "app" / "modules" / rel).read_text(encoding="utf-8")
        assert "await file.read()" not in src, f"{rel} still reads the upload unbounded"
        assert "read_import_upload" in src, rel



# ---------------------------------------------------------------- N6 / N5 / LOG-2 / FILE-1 follow-ups
def test_reportlab_refuses_remote_images_but_keeps_local_and_data_images():
    """Fresh interpreter (ReportLab reads its trust settings once). A local server must see NO request for an http image."""
    import subprocess
    import sys
    code = r'''
import base64, http.server, threading
hits = []
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        hits.append(self.path); self.send_response(200); self.end_headers(); self.wfile.write(b"x")
    def log_message(self, *a): pass
srv = http.server.HTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
import app.core.reporting.pdf_safety
from reportlab import rl_config
from reportlab.lib.utils import open_for_read
assert rl_config.trustedSchemes == ["data"] and rl_config.trustedHosts and rl_config.trustedHosts != []
for url in (f"http://127.0.0.1:{port}/x.png", f"https://127.0.0.1:{port}/x.png", "file:///etc/hosts"):
    try:
        open_for_read(url); raise SystemExit("OPENED " + url)
    except IOError:
        pass
assert not hits, hits
assert open_for_read("data:image/png;base64," + base64.b64encode(b"xx").decode()).read() == b"xx"
open_for_read("app/utils/templates/premnath_logo_mark.png").close()
print("OK")
'''
    out = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, '.'); exec(sys.stdin.read())"], input=code,
                         capture_output=True, text=True, cwd=str(REPO / "backend"))
    assert out.stdout.strip().endswith("OK"), out.stdout + out.stderr


def test_roster_import_uses_capped_reader_and_row_cap():
    src = (REPO / "backend" / "app" / "modules" / "hr" / "routes" / "roster.py").read_text(encoding="utf-8")
    assert "await file.read()" not in src and "read_import_upload(file)" in src and "rows[:20001]" in src


def test_punch_xlsx_error_hides_library_text_and_says_how_to_fix(caplog):
    from app.modules.hr.services import punches
    with caplog.at_level(logging.WARNING):
        with pytest.raises(HTTPException) as e:
            punches.read_rows("punches.xlsx", b"PK\x03\x04 not really a workbook /srv/secret/path")
    assert e.value.status_code == 400
    assert "/srv/secret" not in e.value.detail and "save it again as .xlsx" in e.value.detail


def test_crm_downloads_use_safe_file_headers():
    for rel in ("crm/routes/activities.py", "crm/routes/documents.py"):
        src = (REPO / "backend" / "app" / "modules" / rel).read_text(encoding="utf-8")
        assert 'f\'inline; filename="' not in src and "file_headers(" in src and "media_type_for(" in src, rel
