"""Local AI assistant proxy: /ai/status, /ai/chat and /ai/ocr.

The assistant is a separate local service that answers guide / how-to / policy
questions. It has no access to ERP data and cannot write anything, so any signed-in,
active user may call these routes (no permission module). The question and the
reply are never logged, stored or audited. A picture or PDF sent to /ai/ocr is read in memory
and never saved; a PDF page's own text is used as is, a scanned page goes to the assistant's OCR;
the text is returned only to the caller.
"""
import io
import re
import threading
import time
from collections import defaultdict, deque
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, field_validator
from pypdf import PdfReader

from app.core.config import settings
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user

router = APIRouter(prefix="/ai", tags=["AI assistant"])

TIMEOUT_SECONDS = 5.0
MAX_MESSAGE = 500
CHAT_LIMIT = 20
CHAT_WINDOW = 60.0

OCR_TIMEOUT_SECONDS = 60.0
MAX_PICTURE = 8 * 1024 * 1024
OCR_LIMIT = 5
MAX_PDF_PAGES = 10
# a PDF page with at least this many characters of its own text is taken as is (no OCR)
MIN_PAGE_TEXT = 80
# a picture smaller than this on a PDF page is a logo, not a scanned page
MIN_SCAN_BYTES = 50_000

_hits: dict[int, deque] = defaultdict(deque)
_ocr_hits: dict[int, deque] = defaultdict(deque)
_lock = threading.Lock()

NOT_ON = (
    "The assistant is not switched on on this server. An administrator must set AI_SERVICE_URL."
)


class ChatRequest(BaseModel):
    message: str

    @field_validator("message", mode="before")
    @classmethod
    def _check(cls, v):
        if not isinstance(v, str):
            raise ValueError("Type your question as text, between 1 and 500 characters.")
        v = v.strip()
        if not v:
            raise ValueError("The question is empty. Type your question, between 1 and 500 characters.")
        if len(v) > MAX_MESSAGE:
            raise ValueError(
                f"The question is {len(v)} characters long; the limit is {MAX_MESSAGE}. Shorten it and send again."
            )
        return v


class ChatResponse(BaseModel):
    reply: str
    intent: Optional[str] = None
    confidence: Optional[float] = None
    status: Optional[str] = None


def _base_url() -> str:
    return (settings.AI_SERVICE_URL or "").strip().rstrip("/")


def _check_rate(user_id: int) -> None:
    now = time.monotonic()
    with _lock:
        q = _hits[user_id]
        while q and now - q[0] > CHAT_WINDOW:
            q.popleft()
        if len(q) >= CHAT_LIMIT:
            raise HTTPException(
                status_code=429,
                detail=f"You have asked {CHAT_LIMIT} questions in the last minute, which is the limit. Wait a minute and ask again.",
            )
        q.append(now)


@router.get("/status")
def ai_status(user: User = Depends(get_current_user)):
    return {"enabled": bool(_base_url())}


@router.post("/chat", response_model=ChatResponse)
def ai_chat(payload: ChatRequest, user: User = Depends(get_current_user)):
    base = _base_url()
    if not base:
        raise HTTPException(status_code=503, detail=NOT_ON)
    _check_rate(user.id)
    headers = {}
    if settings.AI_SERVICE_TOKEN:
        headers["X-AI-Token"] = settings.AI_SERVICE_TOKEN
    try:
        r = httpx.post(f"{base}/ask", json={"text": payload.message}, headers=headers, timeout=TIMEOUT_SECONDS)
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="The assistant took longer than 5 seconds to answer. Try again in a moment; if it keeps happening, ask an administrator to check the assistant service.",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="The assistant service cannot be reached. Try again later; if it keeps happening, ask an administrator to start the assistant service and check AI_SERVICE_URL.",
        )
    code = r.status_code
    if code == 401:
        raise HTTPException(
            status_code=503,
            detail="The assistant service refused this server's access token. An administrator must make AI_SERVICE_TOKEN match the assistant service's token.",
        )
    if code == 400:
        raise HTTPException(status_code=422, detail="The assistant could not read that question. Rephrase it (1 to 500 characters) and send again.")
    if code == 413:
        raise HTTPException(status_code=422, detail="The question is too long for the assistant. Shorten it to 500 characters or fewer and send again.")
    if code == 404:
        raise HTTPException(
            status_code=503,
            detail="The assistant service does not offer the question endpoint. An administrator must check that AI_SERVICE_URL points to the assistant service.",
        )
    if code != 200:
        raise HTTPException(
            status_code=503,
            detail=f"The assistant service had a problem (status {code}). Try again later; if it keeps happening, ask an administrator to check the assistant service.",
        )
    try:
        data = r.json()
        reply = data["reply"]
        if not isinstance(reply, str):
            raise ValueError
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="The assistant service sent an answer this server could not read. An administrator must check that the assistant service version matches.",
        )
    conf = data.get("confidence")
    return ChatResponse(
        reply=reply,
        intent=data.get("intent") if isinstance(data.get("intent"), str) else None,
        confidence=float(conf) if isinstance(conf, (int, float)) else None,
        status=data.get("status") if isinstance(data.get("status"), str) else None,
    )


class OcrResponse(BaseModel):
    lines: list[list[str]]
    text: str
    ms: Optional[int] = None
    # pieces left out because they did not read as printed text (stamps, signatures, logos)
    skipped: int = 0
    # False when most of the picture is not printed text (slide, diagram, photo of a thing)
    document: bool = True
    # where the text came from: "picture" (OCR), "pdf_text" (the PDF's own text, exact),
    # "pdf_mixed" (some PDF pages were scans and were read by OCR)
    source: str = "picture"
    pages: int = 1


def _check_ocr_rate(user_id: int) -> None:
    now = time.monotonic()
    with _lock:
        q = _ocr_hits[user_id]
        while q and now - q[0] > CHAT_WINDOW:
            q.popleft()
        if len(q) >= OCR_LIMIT:
            raise HTTPException(
                status_code=429,
                detail=f"You have sent {OCR_LIMIT} files in the last minute, which is the limit. Wait a minute and send again.",
            )
        q.append(now)


def _picture_kind(data: bytes) -> Optional[str]:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return None


def _read_picture(base: str, data: bytes, kind: str) -> dict:
    """Send one picture to the assistant's /ocr; return {lines, skipped, document, ms} or raise a clear error."""
    headers = {"Content-Type": kind}
    if settings.AI_SERVICE_TOKEN:
        headers["X-AI-Token"] = settings.AI_SERVICE_TOKEN
    try:
        r = httpx.post(f"{base}/ocr", content=data, headers=headers, timeout=OCR_TIMEOUT_SECONDS)
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Reading the picture took longer than 60 seconds. Crop the picture to the part you need and send again.",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="The assistant service cannot be reached. Try again later; if it keeps happening, ask an administrator to start the assistant service and check AI_SERVICE_URL.",
        )
    code = r.status_code
    if code == 401:
        raise HTTPException(
            status_code=503,
            detail="The assistant service refused this server's access token. An administrator must make AI_SERVICE_TOKEN match the assistant service's token.",
        )
    if code == 415:
        raise HTTPException(
            status_code=415,
            detail="The picture could not be opened. It may be damaged or larger than 40 million pixels; save it again as JPEG or PNG and send again.",
        )
    if code == 413:
        raise HTTPException(status_code=413, detail="The picture is larger than 8 MB. Crop it or lower its resolution and send again.")
    if code == 404:
        raise HTTPException(
            status_code=503,
            detail="The assistant service does not offer picture reading. An administrator must update the assistant service to the version with OCR.",
        )
    if code == 503:
        raise HTTPException(
            status_code=503,
            detail="Picture reading is not switched on in the assistant service (the OCR model is missing). An administrator must install data/ocr_model.bin.",
        )
    if code != 200:
        raise HTTPException(
            status_code=503,
            detail=f"The assistant service had a problem reading the picture (status {code}). Try again later; if it keeps happening, ask an administrator to check the assistant service.",
        )
    try:
        body = r.json()
        lines = [[str(c) for c in line] for line in body["lines"]]
        if not isinstance(body["text"], str):
            raise ValueError
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="The assistant service sent an answer this server could not read. An administrator must check that the assistant service version matches.",
        )
    ms, skipped = body.get("ms"), body.get("skipped")
    return {
        "lines": lines,
        "ms": int(ms) if isinstance(ms, (int, float)) else 0,
        "skipped": int(skipped) if isinstance(skipped, int) and skipped >= 0 else 0,
        "document": body.get("document") is not False,
    }


def _page_text_lines(page) -> list[list[str]]:
    """A PDF page's own text as lines split into cells. Layout mode keeps the columns of a
    Tally PO apart (plain mode runs a whole page into one line); 3+ spaces separate cells."""
    try:
        text = page.extract_text(extraction_mode="layout") or ""
    except Exception:
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
    lines = []
    for ln in text.splitlines():
        cells = [c for c in re.split(r"\s{3,}", ln.strip()) if c]
        if cells:
            lines.append(cells)
    return lines


def _read_pdf(base: str, data: bytes) -> OcrResponse:
    """A PDF: take each page's own text when it has some (exact); a scanned page (no text, one big
    picture) goes to OCR. The PDF is read in memory only."""
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise HTTPException(
                status_code=422,
                detail="The PDF is password-protected. Open it, save or print it again without a password, and send that copy.",
            )
        pages = list(reader.pages)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=422,
            detail="The PDF could not be opened; it may be damaged. Open it on your computer, save it again (or print it to PDF), and send that copy.",
        )
    if not pages:
        raise HTTPException(status_code=422, detail="The PDF has no pages. Choose another file.")
    if len(pages) > MAX_PDF_PAGES:
        raise HTTPException(
            status_code=413,
            detail=f"The PDF has {len(pages)} pages; the limit is {MAX_PDF_PAGES}. Send only the pages you need (print the page range to a new PDF).",
        )
    out: list[list[str]] = []
    skipped, ms, ocr_pages, document = 0, 0, 0, True
    for n, page in enumerate(pages, 1):
        if len(pages) > 1:
            out.append([f"Page {n}"])
        own = _page_text_lines(page)
        if sum(len(c) for ln in own for c in ln) >= MIN_PAGE_TEXT:
            out.extend(own)
            continue
        # scanned page: read its largest PNG/JPEG picture, keep any small own text after it
        picture, kind = None, None
        try:
            for img in page.images:
                k = _picture_kind(img.data)
                if k and len(img.data) <= MAX_PICTURE and (picture is None or len(img.data) > len(picture)):
                    picture, kind = img.data, k
        except Exception:
            picture = None
        if picture is not None and len(picture) >= MIN_SCAN_BYTES:
            res = _read_picture(base, picture, kind)
            out.extend(res["lines"])
            skipped += res["skipped"]
            ms += res["ms"]
            document = document and res["document"]
            ocr_pages += 1
        out.extend(own)
    if len(pages) > 1 and all(len(line) == 1 and line[0].startswith("Page ") for line in out):
        out = []
    return OcrResponse(
        lines=out,
        text="\n".join("  |  ".join(line) for line in out),
        ms=ms or None,
        skipped=skipped,
        document=document,
        source="pdf_mixed" if ocr_pages else "pdf_text",
        pages=len(pages),
    )


@router.post("/ocr", response_model=OcrResponse)
def ai_ocr(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Read the text of a PNG/JPEG picture or a PDF (bill, invoice, PO, label). Nothing is stored."""
    base = _base_url()
    if not base:
        raise HTTPException(status_code=503, detail=NOT_ON)
    _check_ocr_rate(user.id)
    data = file.file.read(MAX_PICTURE + 1)
    if not data:
        raise HTTPException(status_code=422, detail="The file is empty. Choose a PNG or JPEG picture or a PDF and send again.")
    if len(data) > MAX_PICTURE:
        raise HTTPException(
            status_code=413,
            detail="The file is larger than 8 MB. Crop the picture, take it at a lower resolution, or send fewer PDF pages, then send again.",
        )
    if data.startswith(b"%PDF-"):
        return _read_pdf(base, data)
    kind = _picture_kind(data)
    if kind is None:
        raise HTTPException(
            status_code=415,
            detail="Only PNG and JPEG pictures and PDF files can be read. For an iPhone (HEIC) photo, take a screenshot or save it as JPEG first.",
        )
    res = _read_picture(base, data, kind)
    return OcrResponse(
        lines=res["lines"],
        text="\n".join("  |  ".join(line) for line in res["lines"]),
        ms=res["ms"] or None,
        skipped=res["skipped"],
        document=res["document"],
    )
