"""Admin override of an ERP lock (owner decision, 2026-12-10).

ERP-standard locks stay in force for every normal user: a posted invoice / voucher / note is
corrected with a credit/debit note or a reversal, a stock posting with a reversal or an
adjustment, an approval decision is final, a master already in use is set inactive instead of
being deleted. Only a portal ADMIN may still edit / delete / cancel such a record - for an
emergency correction that would otherwise need a direct database change.

Every override:
  * is refused for anyone but an admin (403 naming the lock and the normal way to correct it),
  * needs a written reason (at least 10 characters),
  * writes an audit row `admin_override_<action>` with the reason, and the before / after values
    when the caller passes them.

The override never skips the bookkeeping: a route that lets an admin change or remove a posted
document must still reverse / re-post the ledger or stock effect itself (or refuse with the
reason when no clean reversal exists). This helper only decides WHO may and records WHY.

Usage in a route:

    from app.core.admin_override import admin_override, is_admin

    if locked_reason:                                  # the normal ERP rule says no
        admin_override(db, user, reason=payload.override_reason, lock=locked_reason,
                       entity_type="vendor_invoice", entity_id=inv.id, module_key="accounts",
                       action="edit", summary=f"Posted bill {inv.number} edited")
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.audit import record_audit

MIN_REASON = 10


def is_admin(user) -> bool:
    return bool(user is not None and getattr(user, "role", None) == "admin")


def admin_override(db: Session, user, *, reason: str | None, lock: str, entity_type: str, entity_id: int | None,
                   module_key: str, action: str, summary: str, old_value: dict | None = None,
                   new_value: dict | None = None) -> str:
    """Allow `user` past the ERP lock described by `lock` (the sentence a normal user gets) or raise.

    Returns the cleaned reason so the caller can also store it on the record (remarks / history)."""
    if not is_admin(user):
        raise HTTPException(status_code=403, detail=f"{lock} Only a portal admin can override this, with a written reason.")
    text = (reason or "").strip()
    if len(text) < MIN_REASON:
        raise HTTPException(status_code=422, detail=(
            f"{lock} As an admin you can still do it, but write why in 'Reason for admin override' "
            f"(at least {MIN_REASON} characters) — it is recorded in the audit log."))
    record_audit(db, entity_type=entity_type, entity_id=entity_id, action=f"admin_override_{action}", module_key=module_key,
                 summary=f"Admin override — {summary}. Reason: {text}", old_value=old_value, new_value=new_value,
                 user_id=user.id)
    return text
