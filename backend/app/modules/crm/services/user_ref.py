"""Resolve a free-text CRM person name to a user id (security review 2026-11-26, AZA-9).

CRM keeps the display name on Tender.bd_owner, Inquiry.followup_assigned_to and
Activity.assigned_to for screens and exports. The data scope matches the paired id column
(bd_owner_id / followup_assigned_to_id / assigned_to_id), so every write that sets the name
also sets the id through here. The match is exact (case-insensitive, trimmed) against ACTIVE
users by name or e-mail; zero or several matches return None, the id stays empty and the name
alone keeps working as the legacy fallback — we never guess between two people with one name."""
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.modules.main.models.user import User


def resolve_user_id(db: Session, name: str | None) -> int | None:
    """Id of the one active user called `name` (or with that e-mail); None if unknown or ambiguous."""
    key = (name or "").strip().lower()
    if not key:
        return None
    rows = db.query(User.id).filter(
        User.is_active == True,  # noqa: E712
        or_(func.lower(func.trim(User.name)) == key, func.lower(func.trim(User.email)) == key),
    ).limit(2).all()
    return rows[0][0] if len(rows) == 1 else None
