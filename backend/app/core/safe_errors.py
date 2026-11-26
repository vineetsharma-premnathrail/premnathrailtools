"""Turn an unexpected exception into a real, safe API error.

The exception text of a library (reportlab, openpyxl, httpx, Graph...) can contain file paths, table names,
URLs or tokens, so it must never be sent to the browser. `internal_error` writes the full traceback to the
server log under a short reference and returns an HTTPException that says what failed, what to try, and the
reference IT can search for in the log."""
from __future__ import annotations

import logging
import uuid

from fastapi import HTTPException

_log = logging.getLogger("app.errors")


def internal_error(what: str, exc: BaseException, fix: str = "Try again; if it keeps failing, tell IT the reference below.",
                   status_code: int = 500) -> HTTPException:
    ref = uuid.uuid4().hex[:8].upper()
    _log.error("%s [ref %s]: %s: %s", what, ref, exc.__class__.__name__, exc, exc_info=(type(exc), exc, exc.__traceback__))
    return HTTPException(status_code=status_code, detail=f"{what} {fix} (Reference {ref}.)")
