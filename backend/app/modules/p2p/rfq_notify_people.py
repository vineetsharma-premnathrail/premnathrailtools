"""The RFQ's "CC" list (owner, 2026-11-26): people the buyer wants told that an RFQ went out to vendors -
the "CC" of an RFQ, as the requisition has its Notify list (pr_notify_people.py). They are informed, never
asked to approve, and they are NEVER copied on the vendor's email.

- The list is saved with the RFQ (draft or not); the notification (bell + email + Teams, by the channels of
  the type `rfq_notify`) goes out once, when the RFQ is submitted (notified_at). Someone added to a sent RFQ
  is told at once.
- A person on the list may open the RFQ read-only whatever their Procurement data scope says
  (routes/rfq.py: _get_rfq_or_404(read_only=True) / ensure_rfq_readable(allow_cc=True), GET routes only), so the
  link in the notice works. Prices still follow their Prices switch on R.F.Q.
- Anyone active may be copied, also without View on R.F.Q (owner, 2026-11-30: "only they get notification and
  email"). Such a person gets the notice with the RFQ details in its text and NO link to the RFQ (a link would
  only open "You can't open R.F.Q").
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.permission_registry import can_view_tab
from app.modules.main.models.user import User
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_invite import RFQVendorInvite
from app.modules.p2p.models.rfq_notify_user import RFQNotifyUser
from app.utils.notifications import notify_user

logger = logging.getLogger(__name__)

MAX_NOTIFY = 25
NOTIFY_TYPE = "rfq_notify"


def _label(user: User) -> str:
    return user.name or user.email


def sync_notify_users(db: Session, rfq: RFQ, user_ids: list[int] | None, actor: User) -> None:
    """Make the RFQ's CC list exactly `user_ids` (None = leave it as it is - an older client that does not
    send the field). The RFQ's buyer and whoever started it are never on it (it is theirs). 400 with the
    reason for an unknown / inactive person or more than MAX_NOTIFY people. Not being able to open RFQs is no
    reason to refuse: that person is told without a link (send_pending)."""
    if user_ids is None:
        return
    wanted: list[int] = []
    for uid in user_ids:
        if uid and uid not in wanted and uid not in (rfq.buyer_id, rfq.created_by_id):
            wanted.append(uid)
    if len(wanted) > MAX_NOTIFY:
        raise HTTPException(status_code=400, detail=(
            f"You picked {len(wanted)} people to copy - at most {MAX_NOTIFY} can be named on one RFQ. Remove a few."))
    if wanted:
        found = {u.id: u for u in db.query(User).filter(User.id.in_(wanted)).all()}
        if any(uid not in found for uid in wanted):
            raise HTTPException(status_code=400, detail=(
                "One of the people picked to be copied no longer exists in the portal. Remove them from the list and save again."))
        for uid in wanted:
            person = found[uid]
            if not getattr(person, "is_active", True):
                raise HTTPException(status_code=400, detail=(
                    f"{_label(person)} is no longer active in the portal, so cannot be copied. Remove them and save again."))
    keep = set(wanted)
    for row in list(rfq.notify_users):
        if row.user_id not in keep:
            rfq.notify_users.remove(row)
    have = {row.user_id for row in rfq.notify_users}
    for uid in wanted:
        if uid not in have:
            rfq.notify_users.append(RFQNotifyUser(user_id=uid, added_by_id=actor.id))


def names_of(db: Session, rfqs: list[RFQ]) -> dict[int, str]:
    """user id -> name of everyone copied on any of these RFQs, in one query (a list page)."""
    ids = {r.user_id for rfq in rfqs for r in (rfq.notify_users or [])}
    return {u.id: _label(u) for u in db.query(User).filter(User.id.in_(ids)).all()} if ids else {}


def people_out(db: Session, rfq: RFQ, names: dict[int, str] | None = None) -> list[dict]:
    """[{user_id, name, notified_at}] for the response. `names` = names_of(...) of the page (no query per RFQ)."""
    rows = list(rfq.notify_users or [])
    if not rows:
        return []
    if names is None:
        names = {u.id: _label(u) for u in db.query(User).filter(User.id.in_([r.user_id for r in rows])).all()}
    return [{"user_id": r.user_id, "name": names.get(r.user_id, f"user #{r.user_id}"), "notified_at": r.notified_at} for r in rows]


def send_pending(db: Session, rfq: RFQ, actor: User) -> int:
    """Tell everyone on the list who has not been told yet. Only for an RFQ that has left draft. Never raises
    (a notice must not undo the save); returns how many were told. The caller commits (the notifications and
    notified_at are plain rows of the session; the emails go out after that commit)."""
    if rfq.status == "draft":
        return 0
    pending = [row for row in rfq.notify_users if row.notified_at is None]
    if not pending:
        return 0
    try:
        from app.modules.p2p.models.p2p_request import P2PRequest

        pr = db.get(P2PRequest, rfq.p2p_request_id)
        qty_by_line = {r.pr_item_id: r.quantity for r in rfq.items if r.withdrawn_at is None}
        lines = [i for i in (pr.items if pr is not None else []) if i.id in qty_by_line]
        names = "; ".join(f"{i.item_name} x {qty_by_line[i.id]:g} {i.unit or ''}".strip() for i in lines[:5]) + (" ..." if len(lines) > 5 else "")
        vendors = db.query(RFQVendorInvite).filter(RFQVendorInvite.rfq_id == rfq.id).count()
        due = f" Quotes are due by {rfq.quote_due_date:%d-%m-%Y}." if rfq.quote_due_date else ""
        buyer = db.get(User, rfq.buyer_id) if rfq.buyer_id else actor
        who = _label(buyer or actor)
        pr_no = pr.p2p_number if pr is not None else "its requisition"
        message = (f"{who} sent RFQ {rfq.rfq_number} (requisition {pr_no}) to {vendors} vendor(s) and asked for you to be told. "
                   f"{len(lines)} line(s): {names or 'none'}.{due} This is for your information - you are not an approver.")
    except Exception:  # noqa: BLE001 - the wording must never stop the notice
        logger.exception("Could not word the RFQ copy notice for %s", rfq.rfq_number)
        message = f"RFQ {rfq.rfq_number} was sent to vendors and you were copied. This is for your information - you are not an approver."
    now = datetime.now(timezone.utc)
    told = 0
    people = {u.id: u for u in db.query(User).filter(User.id.in_([row.user_id for row in pending])).all()}
    for row in pending:
        person = people.get(row.user_id)
        # Only someone who can open R.F.Q gets the link; the others are told by the text alone.
        linked = person is not None and can_view_tab(person, "p2p", "rfq")
        try:
            notify_user(db, user_id=row.user_id, title=f"RFQ {rfq.rfq_number} sent to vendors - for your information",
                        message=message, notification_type=NOTIFY_TYPE,
                        entity_type="rfq" if linked else None, entity_id=rfq.id if linked else None)
            row.notified_at = now
            told += 1
        except Exception:  # noqa: BLE001 - the row stays pending and is tried again at the next send
            continue
    return told
