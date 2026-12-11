"""Rules for changing an employee document's details (2026-12-10), shared by HR and Organization.

`validate_document_meta_change(document, changes)` refuses the two changes that would break the joining-document
checklist or expose identity papers:
  * a joining (checklist) document keeps its document type — the file satisfies that checklist item;
  * a sensitive checklist document (PAN, Aadhaar, UAN, ESIC, bank, medical, police, previous employment)
    stays 'HR Only'.
`changes` is the cleaned dict of fields being changed (e.g. payload.model_dump(exclude_unset=True), strings stripped).
"""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.modules.hr.services.access import HR_ONLY_CONFIDENTIALITY
from app.modules.main.models.user_document import UserDocument


def validate_document_meta_change(document: UserDocument, changes: dict[str, Any]) -> None:
    """Raise 422 when `changes` would change a joining document's type or make a sensitive one visible beyond HR."""
    from app.modules.hr.services.workforce_rules import SENSITIVE_DOCUMENTS

    if document.checklist_key and "document_type" in changes and changes["document_type"] != document.document_type:
        raise HTTPException(status_code=422, detail=(
            f"'{document.document_name}' is a joining document ({document.document_type}), so its type can't be changed. "
            "If the wrong file was uploaded, delete it and upload it again under the right type."))
    if document.checklist_key in SENSITIVE_DOCUMENTS and "confidentiality" in changes \
            and changes["confidentiality"] != HR_ONLY_CONFIDENTIALITY:
        raise HTTPException(status_code=422, detail=(
            f"'{document.document_name}' holds statutory / identity details, so it stays '{HR_ONLY_CONFIDENTIALITY}'."))
