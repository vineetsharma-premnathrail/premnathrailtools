"""Edit the details (not the file) of an uploaded document: company, plant and user documents.

The file itself is never replaced here (upload a new one and delete the old); only the
describing fields - type, name, number, dates, issuing authority, confidentiality, tags,
remarks (+ description / version / status where the table has them)."""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from pydantic import BaseModel


class DocumentMetaUpdate(BaseModel):
    """Only the fields sent are changed. Fields a document table does not have are ignored."""
    document_type: str | None = None
    document_name: str | None = None
    document_number: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    issuing_authority: str | None = None
    description: str | None = None
    confidentiality: str | None = None
    tags: list[str] | None = None
    remarks: str | None = None
    version: str | None = None
    status: str | None = None
    # Admin only: needed when the document is locked (e.g. already verified by HR).
    override_reason: str | None = None


_REQUIRED = {"document_type": "Document type", "document_name": "Document name"}


def apply_document_meta(document, payload: DocumentMetaUpdate) -> tuple[dict, dict]:
    """Set the sent fields on `document`; returns (old, new) of what really changed.

    Raises 422 for a blanked required field or an expiry date before the issue date."""
    changes = payload.model_dump(exclude_unset=True)
    changes.pop("override_reason", None)
    old: dict = {}
    new: dict = {}
    for field, value in changes.items():
        if not hasattr(document, field):
            continue
        if isinstance(value, str):
            value = value.strip() or None
        if field == "tags" and value is not None:
            value = [t.strip() for t in value if t and t.strip()] or None
        if field in _REQUIRED and not value:
            raise HTTPException(status_code=422, detail=f"{_REQUIRED[field]} cannot be blank - enter it or leave the field unchanged.")
        if getattr(document, field) != value:
            old[field] = getattr(document, field)
            new[field] = value
    issue = new.get("issue_date", getattr(document, "issue_date", None))
    expiry = new.get("expiry_date", getattr(document, "expiry_date", None))
    if issue and expiry and expiry < issue:
        raise HTTPException(status_code=422, detail=(
            f"Expiry date {expiry:%d-%m-%Y} is before the issue date {issue:%d-%m-%Y} - correct one of the two dates."))
    for field, value in new.items():
        setattr(document, field, value)
    return old, new


def describe_changes(new: dict) -> str:
    return ", ".join(k.replace("_", " ") for k in new) or "nothing"


# Identity / bank / statutory numbers (PAN, Aadhaar, UAN, account no.) never enter the audit trail in clear.
_MASKED_FIELDS = ("document_number",)


def masked_for_audit(values: dict) -> dict:
    """Copy of `values` with document numbers reduced to '••••' + last 4 (app.core.audit.mask_value)."""
    from app.core.audit import mask_value

    return {k: (mask_value(v) if k in _MASKED_FIELDS else v) for k, v in values.items()}
