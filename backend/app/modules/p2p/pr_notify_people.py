"""The requisition's Notify list (owner, 2026-11-23): people of other
departments the requester wants told that the PR was raised — the "CC" of a
requisition. They are informed, never asked to approve.

- The list is saved with the requisition (draft or not); the notification goes
  out once, when the requisition is submitted (notified_at). Someone added
  later gets it at the next submit / save-and-submit.
- A person on the list may open the requisition read-only whatever their
  Procurement data scope says (access.py), so the link in the notice works.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.main.models.user import User
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.p2p_request_notify_user import P2PRequestNotifyUser
from app.utils.notifications import notify_user

MAX_NOTIFY = 25
NOTIFY_TYPE = "p2p_request_notify"


def sync_notify_users(db: Session, pr: P2PRequest, user_ids: list[int] | None, actor: User) -> None:
    """Make the requisition's Notify list exactly `user_ids` (None = leave it as
    it is — an older client that doesn't send the field). The requester is
    never on it (they raised it). Raises 400 for an unknown / inactive person."""
    if user_ids is None:
        return
    wanted: list[int] = []
    for uid in user_ids:
        if uid and uid not in wanted and uid != pr.requested_by_id:
            wanted.append(uid)
    if len(wanted) > MAX_NOTIFY:
        raise HTTPException(status_code=400, detail=(
            f"You picked {len(wanted)} people to notify — at most {MAX_NOTIFY} can be named on one requisition. "
            "Remove a few, or tell the department head who can pass it on."))
    if wanted:
        found = {u.id: u for u in db.query(User).filter(User.id.in_(wanted)).all()}
        missing = [uid for uid in wanted if uid not in found]
        inactive = [found[uid] for uid in wanted if uid in found and not getattr(found[uid], "is_active", True)]
        if missing:
            raise HTTPException(status_code=400, detail=(
                "One of the people picked under Notify no longer exists in the portal. Remove them from Notify and save again."))
        if inactive:
            names = ", ".join(u.name or u.email for u in inactive)
            raise HTTPException(status_code=400, detail=(
                f"{names} {'is' if len(inactive) == 1 else 'are'} no longer active in the portal, so cannot be notified. "
                "Remove them from Notify and save again."))
    keep = set(wanted)
    for row in list(pr.notify_users):
        if row.user_id not in keep:
            pr.notify_users.remove(row)
    have = {row.user_id for row in pr.notify_users}
    for uid in wanted:
        if uid not in have:
            pr.notify_users.append(P2PRequestNotifyUser(user_id=uid, added_by_id=actor.id))


def send_pending(db: Session, pr: P2PRequest, actor: User) -> None:
    """Tell everyone on the list who hasn't been told yet. Only for a
    requisition that has left draft. Never raises (a notice must not undo the save)."""
    if pr.status == "draft":
        return
    pending = [row for row in pr.notify_users if row.notified_at is None]
    if not pending:
        return
    who = actor.name or actor.email
    lines = list(pr.items or [])
    names = "; ".join(f"{i.item_name} × {i.quantity:g} {i.unit or ''}".strip() for i in lines[:5]) + (" …" if len(lines) > 5 else "")
    need_by = f" Needed by {pr.required_date:%d-%m-%Y}." if pr.required_date else ""
    label = pr.p2p_number + (f" ({pr.project_label})" if pr.project_label else "")
    message = (f"{who} ({pr.department or 'no department'}) raised purchase requisition {label} and asked for you to be told. "
               f"{len(lines)} line(s): {names}.{need_by} This is for your information — you are not an approver.")
    now = datetime.now(timezone.utc)
    for row in pending:
        try:
            notify_user(db, user_id=row.user_id, title=f"Purchase requisition {pr.p2p_number} raised — for your information",
                        message=message, notification_type=NOTIFY_TYPE, entity_type="p2p_request", entity_id=pr.id)
            row.notified_at = now
        except Exception:  # noqa: BLE001 — the row stays pending and is tried again on the next submit
            continue
