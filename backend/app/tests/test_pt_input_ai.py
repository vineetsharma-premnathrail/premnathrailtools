"""PT-2026-12-08-1 (white-hat, authorised): the new AI assistant routes (/ai/status, /ai/chat, /ai/ocr).

Tiny crafted inputs only (a few hundred bytes to a few KB); no load testing. The upstream assistant
service is never called: httpx.post is replaced in every test. xfail(strict=True) = open finding.
"""
import io
import logging
import zlib

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.db.session import get_db
from app.modules.ai_assistant import routes as ai
from app.modules.main.models.user import User

CHAT = "/api/v1/ai/chat"
OCR = "/api/v1/ai/ocr"
STATUS = "/api/v1/ai/status"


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


@pytest.fixture
def api(db, monkeypatch):
    app = FastAPI()
    app.include_router(ai.router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: db
    ai._hits.clear()
    ai._ocr_hits.clear()
    monkeypatch.setattr(settings, "AI_SERVICE_URL", "http://ai.invalid:9")
    monkeypatch.setattr(settings, "AI_SERVICE_TOKEN", "test-only")

    def no_network(*a, **kw):
        raise AssertionError("the assistant service must not be called in this test")

    monkeypatch.setattr(ai.httpx, "post", no_network)
    yield TestClient(app)
    ai._hits.clear()
    ai._ocr_hits.clear()


def _headers(db, email="pt.ai@premnathrail.com", active=True):
    u = User(email=email, name="pt ai", role="user", is_active=active, granular_permissions=[])
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


# ── tiny PDF builder (valid xref offsets) ──────────────────────────────────────────

def _pdf(objs: list[bytes]) -> bytes:
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + o + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for o in offs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def _page_tree_dag(fanout: int, depth: int) -> bytes:
    """Every /Pages node lists the SAME child `fanout` times: fanout**depth pages from < 1 KB."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>"]
    for level in range(depth):
        kid = level + 3
        objs.append(f"<< /Type /Pages /Kids [{' '.join([f'{kid} 0 R'] * fanout)}] /Count 1 >>".encode())
    objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 10 10] >>")
    return _pdf(objs)


def _one_image_many_names(names: int, w: int = 8, h: int = 8) -> bytes:
    """One page, no text, `names` XObject entries that all point at ONE small Flate image."""
    raw = zlib.compress(b"\x00" * (w * h * 3), 9)
    xo = " ".join(f"/Im{i} 4 0 R" for i in range(names))
    return _pdf([
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 10 10] /Resources << /XObject << {xo} >> >> >>".encode(),
        f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB /BitsPerComponent 8 "
        f"/Filter /FlateDecode /Length {len(raw)} >>\nstream\n".encode() + raw + b"\nendstream",
    ])


def _text_pdf(text: str) -> bytes:
    content = f"BT /F1 12 Tf 10 10 Td ({text}) Tj ET".encode()
    return _pdf([
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 100] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
    ])


def _post_pdf(api, headers, data, name="x.pdf"):
    return api.post(OCR, files={"file": (name, data, "application/pdf")}, headers=headers)


# ── PT-INP-02: PDF parsing has no work budget ─────────────────────────────────────

@pytest.mark.xfail(strict=True, reason="PT-INP-02 /ai/ocr flattens the whole PDF page tree before the 10-page limit")
def test_pt_ocr_page_limit_is_enforced_before_the_page_tree_is_expanded(api, db, monkeypatch):
    """A 700-byte PDF declares 4**5 = 1024 pages by repeating one child. pypdf materialises every page
    before the route checks MAX_PDF_PAGES; measured locally ~66 us and ~0.45 KB per page, so a <1 KB
    file with fanout 10 / depth 7 (10 million pages) pins a worker for minutes and needs GBs of memory."""
    import pypdf._doc_common as dc
    made = {"n": 0}
    real = dc.PageObject

    class Counting(real):
        def __init__(self, *a, **kw):
            made["n"] += 1
            super().__init__(*a, **kw)

    monkeypatch.setattr(dc, "PageObject", Counting)
    data = _page_tree_dag(4, 5)
    assert len(data) < 1024
    r = _post_pdf(api, _headers(db), data)
    assert r.status_code in (413, 422)
    assert made["n"] <= ai.MAX_PDF_PAGES + 1, f"{made['n']} page objects were built from a {len(data)}-byte upload"


@pytest.mark.xfail(strict=True, reason="PT-INP-02 /ai/ocr decodes the same embedded image once per resource name")
def test_pt_ocr_does_not_decode_one_image_hundreds_of_times(api, db, monkeypatch):
    """One page without text and 300 /XObject names pointing at ONE image: page.images decodes it 300
    times. Measured locally: 50 names x 1000x1000 px = 0.84 s; 2 x 4000x4000 px = 123 MB peak from 47 KB."""
    import pypdf.generic._image_xobject as ix
    calls = {"n": 0}
    real = ix._xobj_to_image

    def counting(*a, **kw):
        calls["n"] += 1
        return real(*a, **kw)

    monkeypatch.setattr(ix, "_xobj_to_image", counting)
    r = _post_pdf(api, _headers(db), _one_image_many_names(300))
    assert r.status_code == 200, r.text
    assert calls["n"] <= 20, f"the same image was decoded {calls['n']} times for one page"


# ── what already holds ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("data", [
    b"%PDF-",                                   # header only
    b"%PDF-1.7\n" + b"\x00" * 64,               # junk body
    b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 1 0 R >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF",  # self-loop
    _page_tree_dag(1, 1)[:-40],                 # truncated xref / trailer
])
def test_pt_malformed_pdfs_fail_fast_with_a_plain_reason(api, db, data):
    r = _post_pdf(api, _headers(db), data)
    assert r.status_code in (200, 413, 422), r.text
    if r.status_code != 200:
        detail = r.json()["detail"]
        for leak in ("Traceback", "pypdf", "PdfReadError", "File \"", "line ", "\\site-packages"):
            assert leak not in detail


def test_pt_cyclic_page_tree_is_refused(api, db):
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [2 0 R] /Count 1 >>"]
    r = _post_pdf(api, _headers(db), _pdf(objs))
    assert r.status_code == 422
    assert "damaged" in r.json()["detail"]


def test_pt_text_pdf_is_read_in_memory_and_nothing_is_logged(api, db, caplog):
    secret = "PTCANARYTEXT " * 10
    with caplog.at_level(logging.DEBUG):
        r = _post_pdf(api, _headers(db), _text_pdf(secret.strip()))
    assert r.status_code == 200, r.text
    assert r.json()["source"] == "pdf_text" and "PTCANARYTEXT" in r.json()["text"]
    assert "PTCANARYTEXT" not in caplog.text


def test_pt_chat_question_and_reply_are_not_logged(api, db, monkeypatch, caplog):
    def fake(url, json, headers, timeout):
        return httpx.Response(200, json={"reply": "PTREPLYCANARY", "intent": "guide", "confidence": 0.5},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(ai.httpx, "post", fake)
    with caplog.at_level(logging.DEBUG):
        r = api.post(CHAT, json={"message": "PTQUESTIONCANARY how do I issue stock"}, headers=_headers(db))
    assert r.status_code == 200
    assert "PTQUESTIONCANARY" not in caplog.text and "PTREPLYCANARY" not in caplog.text


def test_pt_chat_reply_is_passed_as_plain_text_and_upstream_extras_dropped(api, db, monkeypatch):
    """The widget renders the reply as React text (renderReply.tsx, no HTML). The API passes the reply
    string as-is and drops any extra upstream fields (e.g. html/links/debug)."""
    payload = '<img src=x onerror=alert(1)> **bold** [x](javascript:alert(1))'

    def fake(url, json, headers, timeout):
        return httpx.Response(200, json={"reply": payload, "html": "<script>1</script>", "debug": "/srv/ai/model.bin"},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(ai.httpx, "post", fake)
    r = api.post(CHAT, json={"message": "hi"}, headers=_headers(db))
    assert set(r.json()) == {"reply", "intent", "confidence", "status"}
    assert r.json()["reply"] == payload


@pytest.mark.parametrize("data,ctype", [
    (b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>", "image/png"),
    (b"GIF89a....", "image/png"),
    (b"<html><script>1</script></html>", "application/pdf"),
    (b"PK\x03\x04zip", "image/jpeg"),
])
def test_pt_ocr_accepts_only_real_png_jpeg_or_pdf_bytes(api, db, data, ctype):
    r = api.post(OCR, files={"file": ("x.png", data, ctype)}, headers=_headers(db))
    assert r.status_code == 415


def test_pt_ocr_size_cap_is_on_the_bytes_not_the_header(api, db):
    big = b"\x89PNG\r\n\x1a\n" + b"\x00" * (ai.MAX_PICTURE + 1)
    r = api.post(OCR, files={"file": ("x.png", big, "image/png")}, headers=_headers(db))
    assert r.status_code == 413


def test_pt_ai_routes_need_an_active_signed_in_user(api, db):
    assert api.get(STATUS).status_code == 401
    assert api.post(CHAT, json={"message": "hi"}).status_code == 401
    assert api.post(OCR, files={"file": ("x.png", b"\x89PNG\r\n\x1a\nxx", "image/png")}).status_code == 401
    inactive = _headers(db, "pt.ai.off@premnathrail.com", active=False)
    assert api.get(STATUS, headers=inactive).status_code in (401, 403)


def test_pt_ocr_rate_limit_is_per_user(api, db):
    a = _headers(db, "pt.ai.a@premnathrail.com")
    b = _headers(db, "pt.ai.b@premnathrail.com")
    junk = ("x.bin", b"not a picture", "application/octet-stream")
    for _ in range(ai.OCR_LIMIT):
        assert api.post(OCR, files={"file": junk}, headers=a).status_code == 415
    assert api.post(OCR, files={"file": junk}, headers=a).status_code == 429
    assert api.post(OCR, files={"file": junk}, headers=b).status_code == 415
