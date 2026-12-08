"""AI assistant proxy: status flag, chat and picture (OCR) pass-through, input limits, upstream failures, auth."""
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.db.session import get_db
from app.modules.ai_assistant import routes as ai
from app.modules.ai_assistant.routes import router
from app.modules.main.models.user import User

STATUS = "/api/v1/ai/status"
CHAT = "/api/v1/ai/chat"
OCR = "/api/v1/ai/ocr"
PNG = b"\x89PNG\r\n\x1a\n" + b"rest-of-file"


@pytest.fixture
def api(db, monkeypatch):
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: db
    ai._hits.clear()
    ai._ocr_hits.clear()
    monkeypatch.setattr(settings, "AI_SERVICE_URL", "http://127.0.0.1:9999")
    monkeypatch.setattr(settings, "AI_SERVICE_TOKEN", "tok")
    return TestClient(app)


@pytest.fixture
def headers(db):
    u = User(email="ai@example.com", name="ai", role="user", is_active=True, granular_permissions=[])
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _resp(code, body):
    return httpx.Response(code, json=body, request=httpx.Request("POST", "http://x/ask"))


def test_status_enabled_and_disabled(api, headers, monkeypatch):
    assert api.get(STATUS, headers=headers).json() == {"enabled": True}
    monkeypatch.setattr(settings, "AI_SERVICE_URL", "")
    assert api.get(STATUS, headers=headers).json() == {"enabled": False}


def test_chat_disabled_503(api, headers, monkeypatch):
    monkeypatch.setattr(settings, "AI_SERVICE_URL", "")
    r = api.post(CHAT, json={"message": "hi"}, headers=headers)
    assert r.status_code == 503 and "AI_SERVICE_URL" in r.json()["detail"]


def test_chat_happy_path_passes_only_known_fields(api, headers, monkeypatch):
    seen = {}

    def fake(url, json, headers, timeout):
        seen.update(url=url, json=json, headers=headers, timeout=timeout)
        return _resp(200, {"reply": "Use Store > Issues.", "intent": "guide", "confidence": 0.9, "status": "ok", "secret": "x"})

    monkeypatch.setattr(ai.httpx, "post", fake)
    r = api.post(CHAT, json={"message": "  how do I issue stock?  "}, headers=headers)
    assert r.status_code == 200
    assert r.json() == {"reply": "Use Store > Issues.", "intent": "guide", "confidence": 0.9, "status": "ok"}
    assert seen["url"].endswith("/ask") and seen["json"] == {"text": "how do I issue stock?"}
    assert seen["headers"] == {"X-AI-Token": "tok"} and seen["timeout"] == 5.0


def test_chat_no_token_header_when_unset(api, headers, monkeypatch):
    monkeypatch.setattr(settings, "AI_SERVICE_TOKEN", "")
    seen = {}

    def fake(url, json, headers, timeout):
        seen["h"] = headers
        return _resp(200, {"reply": "ok", "intent": "i", "confidence": 1.0, "status": "ok"})

    monkeypatch.setattr(ai.httpx, "post", fake)
    assert api.post(CHAT, json={"message": "hi"}, headers=headers).status_code == 200
    assert seen["h"] == {}


@pytest.mark.parametrize("msg", ["", "   ", "x" * 501])
def test_chat_bad_length_422(api, headers, msg):
    r = api.post(CHAT, json={"message": msg}, headers=headers)
    assert r.status_code == 422
    assert "500" in str(r.json())


def test_chat_upstream_down_503(api, headers, monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(ai.httpx, "post", boom)
    r = api.post(CHAT, json={"message": "hi"}, headers=headers)
    assert r.status_code == 503 and "cannot be reached" in r.json()["detail"]


def test_chat_upstream_slow_504(api, headers, monkeypatch):
    def slow(*a, **k):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(ai.httpx, "post", slow)
    assert api.post(CHAT, json={"message": "hi"}, headers=headers).status_code == 504


def test_chat_upstream_401_mapped_without_raw_body(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _resp(401, {"error": "RAW-UPSTREAM"}))
    r = api.post(CHAT, json={"message": "hi"}, headers=headers)
    assert r.status_code == 503 and "AI_SERVICE_TOKEN" in r.json()["detail"]
    assert "RAW-UPSTREAM" not in r.text


def test_chat_upstream_500_mapped(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _resp(500, {"error": "RAW-UPSTREAM"}))
    r = api.post(CHAT, json={"message": "hi"}, headers=headers)
    assert r.status_code == 503 and "RAW-UPSTREAM" not in r.text


def test_chat_rate_limit_429(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _resp(200, {"reply": "ok", "intent": "i", "confidence": 1.0, "status": "ok"}))
    for _ in range(20):
        assert api.post(CHAT, json={"message": "hi"}, headers=headers).status_code == 200
    r = api.post(CHAT, json={"message": "hi"}, headers=headers)
    assert r.status_code == 429 and "Wait a minute" in r.json()["detail"]


def test_unauthenticated_refused(api):
    assert api.get(STATUS).status_code in (401, 403)
    assert api.post(CHAT, json={"message": "hi"}).status_code in (401, 403)
    assert api.post(OCR, files={"file": ("a.png", PNG, "image/png")}).status_code in (401, 403)

def _ocr(code, body):
    return httpx.Response(code, json=body, request=httpx.Request("POST", "http://x/ocr"))


def test_ocr_happy_path_sends_bytes_and_returns_lines(api, headers, monkeypatch):
    seen = {}

    def fake(url, content, headers, timeout):
        seen.update(url=url, content=content, headers=headers, timeout=timeout)
        return _ocr(200, {"lines": [["PO No. P2P-2026-0142"], ["Bearing 6205", "40"]], "text": "PO No. P2P-2026-0142\nBearing 6205  |  40", "ms": 310, "width": 9})

    monkeypatch.setattr(ai.httpx, "post", fake)
    r = api.post(OCR, files={"file": ("bill.png", PNG, "image/png")}, headers=headers)
    assert r.status_code == 200
    assert r.json() == {"lines": [["PO No. P2P-2026-0142"], ["Bearing 6205", "40"]], "text": "PO No. P2P-2026-0142\nBearing 6205  |  40", "ms": 310, "skipped": 0, "document": True, "source": "picture", "pages": 1}
    assert seen["url"].endswith("/ocr") and seen["content"] == PNG
    assert seen["headers"] == {"Content-Type": "image/png", "X-AI-Token": "tok"} and seen["timeout"] == 60.0


def test_ocr_rejects_non_picture_415(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: pytest.fail("must not call the service"))
    r = api.post(OCR, files={"file": ("bill.gif", b"GIF89a....", "image/gif")}, headers=headers)
    assert r.status_code == 415 and "PNG and JPEG" in r.json()["detail"]


def test_ocr_empty_and_too_large(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: pytest.fail("must not call the service"))
    assert api.post(OCR, files={"file": ("a.png", b"", "image/png")}, headers=headers).status_code == 422
    monkeypatch.setattr(ai, "MAX_PICTURE", 20)
    r = api.post(OCR, files={"file": ("a.png", PNG + b"x" * 40, "image/png")}, headers=headers)
    assert r.status_code == 413 and "8 MB" in r.json()["detail"]


def test_ocr_disabled_503(api, headers, monkeypatch):
    monkeypatch.setattr(settings, "AI_SERVICE_URL", "")
    r = api.post(OCR, files={"file": ("a.png", PNG, "image/png")}, headers=headers)
    assert r.status_code == 503 and "AI_SERVICE_URL" in r.json()["detail"]


@pytest.mark.parametrize("code,expect", [(415, 415), (503, 503), (404, 503), (500, 503)])
def test_ocr_upstream_errors_mapped_without_raw_body(api, headers, monkeypatch, code, expect):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _ocr(code, {"error": "RAW-UPSTREAM"}))
    r = api.post(OCR, files={"file": ("a.png", PNG, "image/png")}, headers=headers)
    assert r.status_code == expect and "RAW-UPSTREAM" not in r.text


def test_ocr_rate_limit_429(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _ocr(200, {"lines": [], "text": ""}))
    for _ in range(5):
        assert api.post(OCR, files={"file": ("a.png", PNG, "image/png")}, headers=headers).status_code == 200
    r = api.post(OCR, files={"file": ("a.png", PNG, "image/png")}, headers=headers)
    assert r.status_code == 429 and "5 files" in r.json()["detail"]

def test_ocr_passes_skipped_and_document_flags(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: _ocr(200, {"lines": [["QA"]], "text": "QA", "skipped": 169, "document": False, "pieces": [["junk", 0.1, False]]}))
    r = api.post(OCR, files={"file": ("slide.png", PNG, "image/png")}, headers=headers)
    assert r.status_code == 200
    assert r.json() == {"lines": [["QA"]], "text": "QA", "ms": None, "skipped": 169, "document": False, "source": "picture", "pages": 1}

def _pdf(pages):
    """Small PDF: each item is a text string (drawn as real text) or bytes of a JPEG (a scanned page)."""
    from io import BytesIO

    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    buf = BytesIO()
    c = canvas.Canvas(buf)
    for p in pages:
        if isinstance(p, bytes):
            c.drawImage(ImageReader(BytesIO(p)), 50, 300, width=400, height=300)
        else:
            y = 800
            for line in p.splitlines():
                c.drawString(50, y, line)
                y -= 16
        c.showPage()
    c.save()
    return buf.getvalue()


def _jpeg(size=(900, 700)):
    from io import BytesIO
    import random

    from PIL import Image

    rnd = random.Random(7)
    im = Image.new("L", size)
    im.putdata([rnd.randrange(256) for _ in range(size[0] * size[1])])  # noise: large, like a scan
    buf = BytesIO()
    im.save(buf, "JPEG", quality=95)
    return buf.getvalue()


PO_TEXT = "PURCHASE ORDER\nVoucher No. PO/P1/26-27/49/08\nSupplier S.M CORPORATION\nNUT Square Nut M8      70.00 Pcs      2.50      175.00\nTotal 207.00"


def test_pdf_text_pages_read_exactly_without_ocr(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: pytest.fail("a PDF with its own text must not go to OCR"))
    r = api.post(OCR, files={"file": ("po.pdf", _pdf([PO_TEXT, PO_TEXT]), "application/pdf")}, headers=headers)
    assert r.status_code == 200
    d = r.json()
    assert d["source"] == "pdf_text" and d["pages"] == 2 and d["skipped"] == 0
    assert d["lines"][0] == ["Page 1"] and ["Voucher No. PO/P1/26-27/49/08"] in d["lines"] and ["Page 2"] in d["lines"]
    assert ["NUT Square Nut M8", "70.00 Pcs", "2.50", "175.00"] in d["lines"]


def test_pdf_scanned_page_goes_to_ocr(api, headers, monkeypatch):
    seen = {}

    def fake(url, content, headers, timeout):
        seen.update(url=url, kind=headers["Content-Type"], start=content[:3])
        return _ocr(200, {"lines": [["TAX INVOICE"]], "text": "TAX INVOICE", "skipped": 2, "document": True, "ms": 400})

    monkeypatch.setattr(ai.httpx, "post", fake)
    r = api.post(OCR, files={"file": ("scan.pdf", _pdf([_jpeg(), PO_TEXT]), "application/pdf")}, headers=headers)
    assert r.status_code == 200
    d = r.json()
    assert seen["url"].endswith("/ocr") and seen["kind"] == "image/jpeg" and seen["start"] == b"\xff\xd8\xff"
    assert d["source"] == "pdf_mixed" and d["skipped"] == 2 and d["lines"][:2] == [["Page 1"], ["TAX INVOICE"]]


def test_pdf_damaged_and_too_many_pages(api, headers, monkeypatch):
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: pytest.fail("must not call the service"))
    r = api.post(OCR, files={"file": ("bad.pdf", b"%PDF-1.7 garbage", "application/pdf")}, headers=headers)
    assert r.status_code == 422 and "damaged" in r.json()["detail"]
    r = api.post(OCR, files={"file": ("long.pdf", _pdf(["page"] * 11), "application/pdf")}, headers=headers)
    assert r.status_code == 413 and "limit is 10" in r.json()["detail"]
