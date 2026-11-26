"""Size guards shared by every Excel / CSV import.

* The upload is read in chunks and refused as soon as it passes MAX_IMPORT_BYTES, so a huge file never
  fills memory.
* An .xlsx is a zip: a few KB can unpack to gigabytes, so the unpacked size is checked before openpyxl
  opens it.
* Row readers stop at MAX_ROWS + 1 (see `row_limit`) instead of loading every row and counting after.
"""
from __future__ import annotations

import io
import zipfile

from fastapi import HTTPException, UploadFile

MAX_IMPORT_BYTES = 10 * 1024 * 1024  # 10 MB per import file
MAX_UNZIPPED_BYTES = 200 * 1024 * 1024  # what an .xlsx may unpack to
_CHUNK = 1024 * 1024


def _mb(n: int) -> str:
    return f"{n // (1024 * 1024)} MB"


async def read_import_upload(file: UploadFile, limit: int = MAX_IMPORT_BYTES) -> bytes:
    """Read an uploaded import file, stopping at `limit` bytes."""
    buf = bytearray()
    while True:
        chunk = await file.read(_CHUNK)
        if not chunk:
            break
        buf += chunk
        if len(buf) > limit:
            raise HTTPException(
                status_code=413,
                detail=f"'{file.filename or 'The file'}' is larger than {_mb(limit)}, the most one import can take. "
                       "Split it into smaller files (fewer rows each) and import them one by one.")
    return bytes(buf)


def check_import_bytes(raw: bytes, filename: str | None = None, limit: int = MAX_IMPORT_BYTES) -> None:
    """Refuse an oversized file, or an .xlsx that unpacks to far more than its size."""
    name = filename or "The file"
    if len(raw) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"'{name}' is larger than {_mb(limit)}, the most one import can take. Split it into smaller files and import them one by one.")
    if raw[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                unpacked = sum(i.file_size for i in z.infolist())
        except zipfile.BadZipFile:
            return  # not a readable workbook: the reader's own "could not open" message covers it
        if unpacked > MAX_UNZIPPED_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"'{name}' unpacks to {_mb(unpacked)}, more than the {_mb(MAX_UNZIPPED_BYTES)} an import can take. "
                       "Remove images or unused sheets, or split it into smaller files.")


def row_limit(max_rows: int) -> int:
    """How many lines to read from a sheet that has a header row: the header + max_rows + 1, so a file
    that is over the limit is detected without reading the rest."""
    return max_rows + 2


def too_many_rows_message(max_rows: int) -> str:
    return f"The file has more than {max_rows:,} rows — import at most {max_rows:,} at a time by splitting it."
