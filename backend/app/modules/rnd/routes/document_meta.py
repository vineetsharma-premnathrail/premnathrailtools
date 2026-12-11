"""Edit an R&D document's details (title, type, version, description) — 2026-12-10.

The file itself is changed with Replace (routes/documents.py). This router is mounted
through routes/dashboard.py (prefix-less R&D router already in main.py), so the path is
PATCH /api/v1/rnd/documents/{document_id} next to the other document routes.

Who may: the same people who may Replace / Delete the file (_ensure_can_remove: 'Delete' on
R&D › Documents and your own upload, or a file on a project you lead), plus the
R&D › Documents › Edit file details feature (inherits that 'delete' tick)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.permissions import ensure_feature_action, require_app_access
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.rnd.models.document import RND_DOCUMENT_TYPES
from app.modules.rnd.routes.documents import _ensure_can_remove, _get_or_404, _to_response
from app.modules.rnd.schemas.document import RndDocumentResponse

router = APIRouter(prefix="/documents", tags=["RnD Documents"])

TYPE_LABELS = {
    "specification": "Specification", "drawing": "Drawing", "test_report": "Test Report",
    "research_note": "Research Note", "process_document": "Process Document", "other": "Other",
}


class RndDocumentDetailsUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    doc_type: str | None = None
    version: str | None = Field(default=None, max_length=20)
    description: str | None = None


@router.patch("/{document_id}", response_model=RndDocumentResponse)
async def update_document_details(
    document_id: int,
    payload: RndDocumentDetailsUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("rnd")),
):
    doc = _get_or_404(db, document_id, user=user)
    if doc.task_id:
        raise HTTPException(status_code=409, detail=(
            f"'{doc.title}' is a file of an R&D task — its name is the file name. Use Replace on the task to change it."))
    ensure_feature_action(user, "rnd", "documents", "details", "edit")
    _ensure_can_remove(db, doc, user, verb="edit")
    changes = payload.model_dump(exclude_unset=True)
    old = {"title": doc.title, "doc_type": doc.doc_type, "version": doc.version, "description": doc.description}
    if "title" in changes:
        title = (changes["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=422, detail="Title can't be empty — say what the document is, e.g. 'Load test report — frame v2'.")
        doc.title = title
    if "doc_type" in changes:
        if changes["doc_type"] not in RND_DOCUMENT_TYPES:
            raise HTTPException(status_code=422, detail=(
                f"'{changes['doc_type']}' isn't a document type. Pick one of: {', '.join(TYPE_LABELS.values())}."))
        doc.doc_type = changes["doc_type"]
    if "version" in changes:
        doc.version = (changes["version"] or "").strip() or None
    if "description" in changes:
        doc.description = (changes["description"] or "").strip() or None
    new = {"title": doc.title, "doc_type": doc.doc_type, "version": doc.version, "description": doc.description}
    if new != old:
        record_audit(db, entity_type="rnd_document", entity_id=doc.id, action="details_edited", module_key="rnd",
                     summary=f"Details of '{doc.title}' changed", old_value=old, new_value=new, user_id=user.id)
        if doc.project_id:
            record_audit(db, entity_type="rnd_project", entity_id=doc.project_id, action="document_details_edited", module_key="rnd",
                         summary=f"{user.name or user.email} changed the details of document '{doc.title}'", user_id=user.id)
    db.commit()
    db.refresh(doc)
    return _to_response(db, doc)
