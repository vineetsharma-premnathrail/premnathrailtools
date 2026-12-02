"""Signature and stamp images: clean an uploaded image, compose the sign-off block, and stamp it on a PDF (owner, 2026-12-01 / 12-02).

clean_signature  - an uploaded PNG / JPEG photo or scan of a signature or of the company stamp -> a trimmed PNG with a
                   transparent background (near-white pixels made clear), so it sits on the PDF without a white box.
                   The file is re-encoded by Pillow; nothing of the original file (metadata, extra chunks) is kept.
compose_signoff  - the company stamp and the approving Director's signature drawn together as ONE image (the signature
                   over the right part of the stamp); with only one of them, that one.
stamp_pdf        - draws the image (and an optional caption under it) on the chosen pages of a PDF at a position in
                   millimetres from the page's bottom-left corner, by merging a one-page overlay drawn with reportlab.
"""
from __future__ import annotations

import io

from fastapi import HTTPException

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_SIDE_PX = 1200
MAX_PIXELS = 25_000_000
_MM = 72 / 25.4  # PDF points per millimetre


def clean_signature(raw: bytes, filename: str = "", what: str = "signature") -> tuple[bytes, int, int]:
    """(png bytes, width px, height px). 422 with the reason when the file isn't a usable image. `what` names the
    picture in the messages: "signature" (default) or "company stamp"."""
    from PIL import Image, ImageChops, UnidentifiedImageError

    if not raw:
        raise HTTPException(status_code=422, detail=f"The {what} file is empty - choose the image again.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=422, detail=(
            f"The {what} image is {len(raw) / 1024 / 1024:.1f} MB; the limit is 2 MB. Crop it to just the {what} or save it smaller."))
    try:
        img = Image.open(io.BytesIO(raw))  # reads the header only
        if img.format not in ("PNG", "JPEG"):
            raise HTTPException(status_code=422, detail=(
                f"'{filename or 'The file'}' is a {img.format or 'unknown'} file. Upload the {what} as a PNG or JPG image."))
        # Checked on the header, before the pixels are decoded (a small file can hold a huge image); Pillow's global limit is untouched.
        if img.size[0] * img.size[1] > MAX_PIXELS:
            raise HTTPException(status_code=422, detail=(
                f"The {what} image is {img.size[0]} x {img.size[1]} pixels ({img.size[0] * img.size[1] / 1e6:.0f} megapixels); the limit is "
                f"{MAX_PIXELS // 1_000_000} megapixels. Save it smaller (a few hundred pixels across is plenty) and upload again."))
        img.load()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=422, detail=(
            f"'{filename or 'The file'}' could not be read as an image ({exc.__class__.__name__}). Upload the {what} as a PNG or JPG image.")) from exc

    img = img.convert("RGBA")
    if max(img.size) > 2 * MAX_SIDE_PX:  # phone photos: shrink before the work below
        img.thumbnail((2 * MAX_SIDE_PX, 2 * MAX_SIDE_PX))
    # Paper / white background -> transparent; keep the ink. Fade the light grey edge so the strokes stay smooth.
    r, g, b, a = img.split()
    lightest_ink = ImageChops.darker(ImageChops.darker(r, g), b)  # per pixel: min(r, g, b)
    paper_alpha = lightest_ink.point(lambda v: 0 if v >= 235 else (255 if v < 200 else int(255 * (235 - v) / 35)))
    img.putalpha(ImageChops.darker(a, paper_alpha))
    box = img.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
    if box is None:
        raise HTTPException(status_code=422, detail=(
            (f"No signature was found in the image - it looks blank or white. Sign on white paper with a dark pen, photograph or scan it, and upload again."
             if what == "signature" else
             f"No {what} was found in the image - it looks blank or white. Stamp on white paper, photograph or scan it, and upload again.")))
    img = img.crop(box)
    if max(img.size) > MAX_SIDE_PX:
        img.thumbnail((MAX_SIDE_PX, MAX_SIDE_PX))
    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue(), img.size[0], img.size[1]


def _pages(total: int, which: str) -> list[int]:
    if which == "first":
        return [0]
    if which == "all":
        return list(range(total))
    return [total - 1]  # "last"


def compose_signoff(stamp_png: bytes | None, signature_png: bytes | None) -> tuple[bytes, int, int] | None:
    """The company stamp and the Director's signature as ONE picture (png, width px, height px): the stamp on the left, the
    signature laid over its right part and its lower half, like a signed-and-stamped document. With only one of them that one is
    returned unchanged; with neither, None."""
    from PIL import Image

    if not stamp_png and not signature_png:
        return None
    if not stamp_png or not signature_png:
        only = stamp_png or signature_png
        with Image.open(io.BytesIO(only)) as im:
            return only, im.size[0], im.size[1]
    stamp = Image.open(io.BytesIO(stamp_png)).convert("RGBA")
    sig = Image.open(io.BytesIO(signature_png)).convert("RGBA")
    sw, sh = stamp.size
    # The signature is about half the stamp's height and at most as wide as the stamp; it overlaps the stamp's right 40%.
    scale = min(0.55 * sh / sig.size[1], 1.0 * sw / sig.size[0])
    sig = sig.resize((max(int(sig.size[0] * scale), 1), max(int(sig.size[1] * scale), 1)))
    overlap = int(0.4 * sig.size[0])
    sig_x = max(sw - overlap, 0)
    width = max(sw, sig_x + sig.size[0])
    height = sh
    canvas_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    canvas_img.alpha_composite(stamp, (0, 0))
    canvas_img.alpha_composite(sig, (sig_x, max(int(height * 0.62 - sig.size[1] / 2), 0)))
    out = io.BytesIO()
    canvas_img.save(out, format="PNG", optimize=True)
    return out.getvalue(), width, height


def stamp_pdf(pdf: bytes, image_png: bytes, *, pages: str = "last", x_mm: float = 140, y_mm: float = 30,
              width_mm: float = 40, caption: str | None = None, max_height_mm: float | None = None) -> bytes:
    """The PDF with the image drawn on `pages` ("first" / "last" / "all"); its bottom-left corner at
    (x_mm, y_mm) from the page's bottom-left, `width_mm` wide, height in proportion (`max_height_mm` shrinks it, keeping the
    proportion, when it would be taller). Caption (small text) below it."""
    from PIL import Image
    from pypdf import PdfReader, PdfWriter
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    reader = PdfReader(io.BytesIO(pdf))
    total = len(reader.pages)
    if total == 0:
        return pdf
    with Image.open(io.BytesIO(image_png)) as im:
        iw, ih = im.size
    width = max(width_mm, 5) * _MM
    height = width * ih / iw if iw else width / 3
    if max_height_mm and height > max_height_mm * _MM:
        height = max_height_mm * _MM
        width = height * iw / ih if ih else width
    targets = set(_pages(total, pages))

    writer = PdfWriter(clone_from=reader)
    for idx in targets:
        page = writer.pages[idx]
        if page.rotation:
            page.transfer_rotation_to_content()
        box = page.mediabox
        x = float(box.left) + x_mm * _MM
        y = float(box.bottom) + y_mm * _MM
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(float(box.right), float(box.top)))
        c.drawImage(ImageReader(io.BytesIO(image_png)), x, y, width=width, height=height, mask="auto")
        if caption:
            c.setFont("Helvetica", 7)
            c.setFillColorRGB(0.2, 0.2, 0.2)
            c.drawString(x, max(y - 9, 2), caption[:120])
        c.save()
        overlay = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
        page.merge_page(overlay)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
