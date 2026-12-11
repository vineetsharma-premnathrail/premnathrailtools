from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.audit import record_audit
from app.core.permissions import require_app_access, require_feature_action, require_tab_action
from app.modules.main.models.user import User
from app.modules.crm.models.payment_term import PaymentTerm
from app.modules.crm.schemas.payment_term import PaymentTermCreate, PaymentTermUpdate, PaymentTermResponse

router = APIRouter(prefix="/crm/payment-terms", tags=["CRM - Payment Terms"])


def _can_modify(record, user: User) -> bool:
    return user.role == "admin" or record.created_by_id == user.id


@router.get("", response_model=list[PaymentTermResponse])
async def list_payment_terms(
    # Lookup read by every CRM form (inquiry/quotation pickers) — any CRM user; writes need Settings › Edit.
    db: Session = Depends(get_db),
    _user: User = Depends(require_app_access("crm")),
):
    return db.query(PaymentTerm).filter(PaymentTerm.is_deleted == False).order_by(PaymentTerm.id.desc()).all()  # noqa: E712


@router.post("", response_model=PaymentTermResponse, status_code=201)
async def create_payment_term(
    payload: PaymentTermCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("crm", "settings", "edit")),
):
    term = PaymentTerm(**payload.model_dump(), created_by_id=user.id, created_at=datetime.now(timezone.utc))
    db.add(term)
    db.commit()
    db.refresh(term)
    return term


@router.patch("/{term_id}", response_model=PaymentTermResponse)
async def update_payment_term(
    term_id: int,
    payload: PaymentTermUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("crm", "settings", "edit")),
):
    term = db.query(PaymentTerm).filter(PaymentTerm.id == term_id, PaymentTerm.is_deleted == False).first()  # noqa: E712
    if not term:
        raise HTTPException(status_code=404, detail="Payment term not found")
    # CRM settings master: the Settings › Edit tick decides who edits it (owner, 2026-11-14).
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(term, field, value)
    db.commit()
    db.refresh(term)
    return term


@router.delete("/{term_id}")
async def delete_payment_term(
    term_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_action("crm", "settings", "edit")),
):
    term = db.query(PaymentTerm).filter(PaymentTerm.id == term_id, PaymentTerm.is_deleted == False).first()  # noqa: E712
    if not term:
        raise HTTPException(status_code=404, detail="Payment term not found")
    if not _can_modify(term, user):
        raise HTTPException(status_code=403, detail="Only the creator or an admin can delete this payment term.")
    term.is_deleted = True
    term.deleted_at = datetime.now(timezone.utc)
    term.is_default = False
    db.commit()
    return {"success": True}


def _live_term(db: Session, term_id: int) -> PaymentTerm:
    term = db.query(PaymentTerm).filter(PaymentTerm.id == term_id, PaymentTerm.is_deleted == False).first()  # noqa: E712
    if not term:
        raise HTTPException(status_code=404, detail="Payment term not found — it may have been deleted. Reload the list.")
    return term


@router.post("/{term_id}/default", response_model=PaymentTermResponse)
async def set_default_payment_term(
    term_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_feature_action("crm", "settings", "defaults", "edit")),
):
    """Make this the one payment term a new quotation offers first (the previous default is cleared)."""
    term = _live_term(db, term_id)
    previous = db.query(PaymentTerm).filter(PaymentTerm.is_default == True, PaymentTerm.id != term.id).all()  # noqa: E712
    for other in previous:
        other.is_default = False
    term.is_default = True
    record_audit(db, entity_type="crm_payment_term", entity_id=term.id, action="set_default", module_key="crm",
                 summary=f"Payment term '{term.label}' set as the default" + (f" (was '{previous[0].label}')" if previous else "") + ".",
                 user_id=user.id)
    db.commit()
    db.refresh(term)
    return term


@router.delete("/{term_id}/default", response_model=PaymentTermResponse)
async def clear_default_payment_term(
    term_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_feature_action("crm", "settings", "defaults", "edit")),
):
    """No default payment term any more: a new quotation starts with the terms box empty."""
    term = _live_term(db, term_id)
    if term.is_default:
        term.is_default = False
        record_audit(db, entity_type="crm_payment_term", entity_id=term.id, action="clear_default", module_key="crm",
                     summary=f"Payment term '{term.label}' is no longer the default.", user_id=user.id)
        db.commit()
        db.refresh(term)
    return term
