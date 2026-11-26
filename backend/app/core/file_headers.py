"""Headers for returning a stored file to the browser.

The uploader chooses the file name and the MIME type, so neither is trusted:
  * the name goes into Content-Disposition as an ASCII fallback plus an RFC 5987 UTF-8 name, with quotes,
    backslashes and control characters (CR/LF would split the header) removed;
  * the type comes from the file's EXTENSION (same table as middleware/file_safety.py), never from the
    stored MIME type; a page, script or program is only ever shown as text or saved.
`inline` is honoured only for extensions the browser can show safely; everything else is an attachment.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from app.middleware.file_safety import DOWNLOAD_ONLY, INLINE_SAFE, OCTET

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _clean(name: str | None, default: str) -> str:
    cleaned = _CONTROL.sub("", name or "").replace("/", "_").replace("\\", "_").strip()
    return cleaned or default


def _ext(name: str) -> str:
    name = name.strip().rstrip(".").lower()
    return name.rsplit(".", 1)[-1] if "." in name else ""


def media_type_for(filename: str | None) -> str:
    """The type to send, decided by the extension: known viewable/office types as themselves,
    everything else application/octet-stream."""
    ext = _ext(filename or "")
    return INLINE_SAFE.get(ext) or DOWNLOAD_ONLY.get(ext) or OCTET


def content_disposition(filename: str | None, inline: bool = True, default: str = "file") -> str:
    name = _clean(filename, default)
    ascii_name = name.encode("ascii", "ignore").decode().replace('"', "").strip()
    if not ascii_name or ascii_name.startswith("."):  # a name made only of non-ASCII letters keeps its extension
        ascii_name = default + (f".{_ext(name)}" if _ext(name) else "")
    kind = "inline" if inline and _ext(name) in INLINE_SAFE else "attachment"
    return f"{kind}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"


def file_headers(filename: str | None, inline: bool = True, default: str = "file") -> dict[str, str]:
    return {"Content-Disposition": content_disposition(filename, inline, default), "X-Content-Type-Options": "nosniff"}
