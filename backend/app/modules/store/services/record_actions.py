"""Edit / cancel / reverse helpers shared by the Store document routes (2026-12-10).

ERP rule kept: a POSTED stock document is never edited in place. A normal user
corrects it with a new document (return, adjustment, transfer back); a portal
admin may "Reverse" it with a written reason (core/admin_override.py) — that
posts the OPPOSITE movement of every ledger row the document wrote, at the
cost each row moved at, so on-hand stock, bin stock, batches and the
company-wide valuation all end where they were before the document.

Movements with no clean opposite (Quality stock moves under an inspection lot,
job-work consumption) are refused with the reason instead of being guessed.
"""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.organization.services import approval_engine as engine
from app.modules.store.models.item import StoreItem
from app.modules.store.models.stock_transaction import StoreStockTransaction

# Opposite movement per ledger type. None / missing = no clean reversal.
INVERSE: dict[str, str] = {
    "receipt": "return_out", "return_in": "return_out", "manual_in": "manual_out", "adjustment_in": "adjustment_out",
    "issue": "return_in", "return_out": "return_in", "manual_out": "manual_in", "adjustment_out": "adjustment_in",
    "damage": "adjustment_in",
    "quarantine_in": "quarantine_out", "quarantine_out": "quarantine_in",
    "transfer_out": "transfer_in", "transfer_in": "transfer_out",
    "jobwork_in": "jobwork_out", "jobwork_out": "jobwork_in",
    "free_block": "blocked_release", "blocked_release": "free_block",
}
# Inverse types that ADD stock from outside the store (value comes back in).
_INBOUND = {"return_in", "manual_in", "adjustment_in", "quarantine_in", "transfer_in", "receipt"}
# Inverse types that take stock out of Free stock (bin stock must cover them).
_FREE_OUT = {"return_out", "manual_out", "adjustment_out", "transfer_out", "issue", "jobwork_out", "free_block"}
_TYPE_WORDS = {
    "quality_in": "it went into Quality stock under an inspection lot",
    "quality_release": "Quality released it from an inspection lot",
    "quality_block": "Quality blocked it under an inspection lot",
    "blocked_to_quality": "it went back to Quality for re-inspection",
    "quality_hold": "it was pulled into Quality stock for re-inspection",
    "jobwork_to_quality": "it came back from the job worker into Quality stock",
    "jobwork_to_blocked": "it came back from the job worker as Blocked stock",
    "jobwork_consume": "it was used up at the job worker",
}


def posted_rows(db: Session, reference_type: str, reference_number: str) -> list[StoreStockTransaction]:
    return (db.query(StoreStockTransaction)
            .filter(StoreStockTransaction.reference_type == reference_type,
                    StoreStockTransaction.reference_number == reference_number)
            .order_by(StoreStockTransaction.id).all())


def no_clean_reversal(rows: list[StoreStockTransaction]) -> str | None:
    """Why these ledger rows can't be reversed one-for-one, or None."""
    for t in rows:
        if t.transaction_type not in INVERSE:
            why = _TYPE_WORDS.get(t.transaction_type, f"it is a '{t.transaction_type}' movement")
            return (f"One line can't be reversed automatically because {why}. Correct it through that document "
                    "(Quality › Inspection Lots / NCR, or the job-work challan) instead.")
    return None


def reverse_rows(db: Session, rows: list[StoreStockTransaction], *, user, reason: str, label: str,
                 transaction_date: date | None = None, reference_type: str | None = None,
                 reference_number: str | None = None) -> list[StoreStockTransaction]:
    """Posts the opposite of each row (same store, bin, batch and reference),
    at the cost the row moved at. Raises HTTPException(409) with the real
    reason when stock no longer allows it (e.g. part was issued since)."""
    from app.modules.store.services.bins import BinError, ensure_pick_possible
    from app.modules.store.services.stock_ledger import post_stock_transaction
    from app.modules.store.services.valuation import ledger_sort_key

    problem = no_clean_reversal(rows)
    if problem:
        raise HTTPException(status_code=409, detail=f"{label} can't be reversed. {problem}")
    out: list[StoreStockTransaction] = []
    taken: dict[tuple, float] = {}
    for t in sorted(rows, key=lambda r: (ledger_sort_key(r.item_id, r.location_id), r.id)):
        inv = INVERSE[t.transaction_type]
        item = db.get(StoreItem, t.item_id)
        try:
            if inv in _FREE_OUT:
                key = (t.item_id, t.location_id, t.bin_id, t.batch_number)
                ensure_pick_possible(db, item=item, location_id=t.location_id, qty=float(t.quantity), bin_id=t.bin_id,
                                     batch_number=t.batch_number, already=taken.get(key, 0.0))
                taken[key] = taken.get(key, 0.0) + float(t.quantity)
            cost: dict = {}
            if inv in _INBOUND:
                if t.value is not None:
                    cost = {"value": float(t.value), "unit_cost": float(t.unit_cost) if t.unit_cost is not None else None}
                elif t.unit_cost is not None:
                    cost = {"unit_cost": float(t.unit_cost)}
            elif inv in _FREE_OUT or inv == "quarantine_out":
                if t.unit_cost is not None and inv not in ("jobwork_out", "free_block"):
                    cost = {"unit_cost": float(t.unit_cost)}
            if cost and t.cost_source:
                cost["cost_source"] = t.cost_source
            out.append(post_stock_transaction(
                db, item_id=t.item_id, location_id=t.location_id, transaction_type=inv, quantity=float(t.quantity),
                bin_id=t.bin_id, batch_number=t.batch_number, reference_type=reference_type or t.reference_type,
                reference_number=reference_number or t.reference_number, transaction_date=transaction_date or date.today(),
                remarks=f"Reversal of {label} by {user.name or user.email}: {reason}"[:1000],
                vendor_name=t.vendor_name, created_by_id=user.id, rate_required=False, **cost,
            ))
        except (ValueError, BinError) as e:
            db.rollback()
            raise HTTPException(status_code=409, detail=f"{label} can't be reversed: {e} Nothing was changed.")
    db.flush()
    return out


def withdraw_for_edit(db: Session, entity_type: str, entity_id: int, user, what: str) -> None:
    """Editing a document that is waiting for approval: its live request is
    cancelled (the edited document is submitted again afterwards)."""
    engine.cancel_for_entity(db, entity_type, entity_id, user, f"{what} edited - submitted again")


def returned_for_changes(db: Session, entity_type: str, entity_id: int) -> bool:
    """True when the latest approval request was RETURNED for changes (the
    document may be corrected and submitted again)."""
    req = engine.latest_request(db, entity_type, entity_id)
    return req is not None and req.status == "returned"


def editable_reason(db: Session, status: str, entity_type: str, entity_id: int, number: str) -> str | None:
    """None when a document may be edited and submitted again (waiting for
    approval, or returned for changes); else the sentence why not."""
    if status == "pending_approval":
        return None
    if status == "rejected" and returned_for_changes(db, entity_type, entity_id):
        return None
    if status == "rejected":
        return (f"{number} was rejected, so it can't be edited — raise a new one with the corrections "
                "(a document returned for changes can be edited and sent again).")
    return (f"{number} is {status.replace('_', ' ')}, so it can't be edited any more — only a document waiting for approval "
            "or returned for changes can be edited. Correct posted stock with a new document.")
