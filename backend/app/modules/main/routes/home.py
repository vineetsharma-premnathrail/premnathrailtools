"""GET /home/summary - the home screen's "needs attention" cards.

Each card is counted with the SAME gate and data scope as the list page it
opens, so the number on the card is the number of rows the user will see
after clicking it. A card the user may not open is left out (never shown as
0). One card failing (a module's settings missing, a bad row) must not take
the whole home screen down: it is logged and skipped.

Approvals waiting and My Tasks are not here - the home page reads them from
/approvals/inbox and /pm-ongoing/my, which it lists in full anyway.
"""
import logging
from collections.abc import Callable
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.data_scope import apply_scope, scope_filter
from app.core.permission_registry import can_feature, can_view_tab
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user

log = logging.getLogger(__name__)

router = APIRouter(prefix="/home", tags=["Home"])


def _service_new(db: Session, user: User) -> dict | None:
    """Service requests nobody has acknowledged yet (status New)."""
    if "erp" not in user.get_apps() or not can_view_tab(user, "erp", "service_requests"):
        return None
    from app.modules.erp.models.service_request import ServiceRequest
    q = db.query(ServiceRequest.id).filter(ServiceRequest.is_deleted == False, ServiceRequest.status == "open")  # noqa: E712
    n = apply_scope(q, user, ServiceRequest, db).count()
    return {"key": "service_new", "app": "erp", "label": "New service requests", "count": n,
            "hint": "Not acknowledged yet", "href": "/dashboard/erp/service-requests?status=open"}


def _crm_followups_overdue(db: Session, user: User) -> dict | None:
    """Open CRM follow-ups whose next follow-up date has passed."""
    if "crm" not in user.get_apps():
        return None
    from app.modules.crm.access import apply_activity_scope, ensure_view_any
    from app.modules.crm.models.activity import Activity
    try:
        ensure_view_any(user)
    except HTTPException:
        return None
    q = db.query(Activity.id).filter(Activity.is_deleted == False)  # noqa: E712
    if not can_feature(user, "crm", "inquiries_tenders", "followups", "view"):
        q = q.filter((Activity.related_module.is_(None)) | (Activity.related_module.notin_(("inquiry", "tender"))))
    q = apply_activity_scope(q, db, user)
    n = q.filter(Activity.status == "Open", Activity.next_followup < date.today()).count()
    return {"key": "crm_followups_overdue", "app": "crm", "label": "Overdue follow-ups", "count": n,
            "hint": "Follow-up date passed", "href": "/dashboard/crm/followups?bucket=overdue"}


def _quality_lots_waiting(db: Session, user: User) -> dict | None:
    """Incoming inspection lots still open (created / in inspection / results recorded)."""
    if "quality" not in user.get_apps() or not can_view_tab(user, "quality", "inspection_lots"):
        return None
    from app.modules.quality.models.inspection_lot import QUALITY_LOT_OPEN_STATUSES, QualityInspectionLot as M
    q = db.query(M.id).filter(M.inspection_type == "incoming", M.status.in_(QUALITY_LOT_OPEN_STATUSES))
    scope = scope_filter(db, user, M)
    if scope is not None:
        q = q.filter(scope)
    return {"key": "quality_lots_waiting", "app": "quality", "label": "Lots waiting inspection", "count": q.count(),
            "hint": "Incoming material", "href": "/dashboard/quality/lots?type=incoming&view=waiting"}


def _store_reorder_due(db: Session, user: User) -> dict | None:
    """Items at or below their reorder point (net of stock already on order)."""
    if not (can_view_tab(user, "store", "stock") and can_feature(user, "store", "stock", "reorder", "view")):
        return None
    from app.modules.store.services.plant_access import user_plant_ids
    from app.modules.store.services.reorder import reorder_rows
    plants = user_plant_ids(db, user)  # None = every plant
    if plants is None:
        rows = reorder_rows(db, category=None, due_only=True, branch_id=None)
    else:
        rows = [r for b in sorted(plants) for r in reorder_rows(db, category=None, due_only=True, branch_id=b)]
    return {"key": "store_reorder_due", "app": "store", "label": "Items to reorder", "count": len(rows),
            "hint": "At or below reorder level", "href": "/dashboard/store/reorder"}


CARDS: list[tuple[str, Callable[[Session, User], dict | None]]] = [
    ("service_new", _service_new),
    ("crm_followups_overdue", _crm_followups_overdue),
    ("quality_lots_waiting", _quality_lots_waiting),
    ("store_reorder_due", _store_reorder_due),
]


@router.get("/summary")
async def home_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cards, unavailable = [], []
    for key, fn in CARDS:
        try:
            card = fn(db, user)
        except Exception:  # one module's card must not break the home screen
            log.exception("home summary card %s failed for user %s", key, user.id)
            db.rollback()
            unavailable.append(key)
            continue
        if card is not None:
            cards.append(card)
    return {"cards": cards, "unavailable": unavailable}
