"""Daily reminder notifications for overdue Purchase Orders.

Runs once a day (wired up in app/main.py) and notifies the PO's buyer (its RFQ's buyer, else the buyer assigned to
the PO's originating PR — falling back to the PO's own creator for an ad-hoc
PO raised with no linked PR) — for every PO whose vendor-promised
expected_delivery has passed while goods are still to come.

Only a PO that is released (final approval given), whose requisition is still
open and which still has a balance is chased (p2p/po_tracking.reminder_pos).
A PO still in approval (its status is "issued" from the moment it is sent for
approval), a short-closed or closed PO (the balance is written off), a PO
received in full, a cancelled one and a draft are never chased.
Fires again every day it remains overdue, same dedup-per-day shape as
app/tasks/followup_reminders.py."""
import asyncio
import logging
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session, object_session

from app.db.session import SessionLocal
from app.modules.main.models.user import User
from app.modules.main.models.notification import Notification
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.po_ref import po_label, po_phrase
from app.modules.p2p.po_tracking import reminder_pos
from app.utils.notifications import notify_user
from app.utils.email import send_po_overdue_email

logger = logging.getLogger(__name__)

OVERDUE = "po_overdue"


def _resolve_buyer_id(po: P2PPurchaseOrder) -> int | None:
    # The PO's own buyer is its RFQ's buyer (one requisition can have POs from several buyers).
    if po.rfq_id:
        session = object_session(po)
        rfq = session.get(RFQ, po.rfq_id) if session else None
        if rfq and rfq.buyer_id:
            return rfq.buyer_id
    if po.p2p_request_id and po.p2p_request:
        return po.p2p_request.assigned_buyer_id or po.created_by_id
    return po.created_by_id


def _already_sent_today(db: Session, user_id: int, po_id: int) -> bool:
    return db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.entity_type == "p2p_purchase_order",
        Notification.entity_id == po_id,
        Notification.notification_type == OVERDUE,
        func.date(Notification.created_at) == date.today(),
    ).first() is not None


def _send_po_overdue_reminders(db: Session) -> None:
    """Pure logic over an already-open session — kept separate from session
    management so tests can call this directly against an isolated test DB."""
    today = date.today()
    pos = reminder_pos(db, today)

    from app.modules.p2p import notify as p2p_notify

    for po, days_overdue in pos:
        buyer_id = _resolve_buyer_id(po)
        # Role event (Procurement › PO delivery overdue) — once per PO, bell / Teams.
        p2p_notify.po_delivery_overdue(db, po, days_overdue, buyer_id)
        if not buyer_id or _already_sent_today(db, buyer_id, po.id):
            continue

        day_word = "day" if days_overdue == 1 else "days"
        notify_user(
            db, user_id=buyer_id,
            title="Purchase Order Overdue",
            message=f"{po_phrase(po)} ({po.vendor_name or 'vendor not set'}) was due {po.expected_delivery.isoformat()} — {days_overdue} {day_word} overdue.",
            notification_type=OVERDUE, entity_type="p2p_purchase_order", entity_id=po.id,
            teams=True,
        )

        buyer = db.query(User).filter(User.id == buyer_id).first()
        if buyer and buyer.email:
            try:
                asyncio.run(send_po_overdue_email(db, po, buyer, days_overdue))
            except Exception:
                logger.exception("Failed to send PO overdue email for PO %s", po_label(po))

    db.commit()


def send_po_overdue_reminders() -> None:
    """Scheduler entry point (see app/main.py) — opens its own DB session
    since it runs outside any request context."""
    db = SessionLocal()
    try:
        _send_po_overdue_reminders(db)
    except Exception:
        db.rollback()
        logger.exception("Failed to send PO overdue reminders")
    finally:
        db.close()
