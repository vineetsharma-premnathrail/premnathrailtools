"""CC01/ECM read-out shared by Design (ECN page) and Production: open work
orders hit by an engineering change, and the Production BOMs raised under it."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.data_scope import apply_scope, ensure_in_scope
from app.core.permission_registry import can_view_tab
from app.core.permissions import GRANT_HINT
from app.db.session import get_db
import app.modules.design.scope  # noqa: F401 - registers the Design data scopes (ECN)
import app.modules.production.authz  # noqa: F401 - registers the Production data scopes (work orders)
from app.modules.design.models.change_notice import DesignChangeNotice
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.production import ecm
from app.modules.production.models.work_order import ProductionWorkOrder

router = APIRouter(prefix="/production/ecm", tags=["Production"])


def _design_or_production(user: User = Depends(get_current_user)) -> User:
    """Design › Change Notices 'View' (the ECN page shows the orders it hits) or Production › Work Orders 'View'.
    Holding the module without that tab is not enough (the matrix tick decides)."""
    if can_view_tab(user, "design", "change_notices") or can_view_tab(user, "production", "work_orders"):
        return user
    raise HTTPException(status_code=403, detail=(
        "You need 'View' on Design › Change Notices or on Production › Work Orders to see the orders an ECN affects. "
        f"{GRANT_HINT}"))


@router.get("/change-notices/{ecn_id}/affected-orders")
async def ecn_affected_orders(ecn_id: int, db: Session = Depends(get_db), _user: User = Depends(_design_or_production)):
    ecn = db.query(DesignChangeNotice).filter(DesignChangeNotice.id == ecn_id, DesignChangeNotice.is_deleted == False).first()  # noqa: E712
    if ecn is None:
        raise HTTPException(status_code=404, detail=f"ECN #{ecn_id} not found")
    via_design = can_view_tab(_user, "design", "change_notices")
    if via_design:
        ensure_in_scope(db, _user, ecn)  # the ECN must be one of the caller's Design records (data access)
    out = ecm.affected_orders(db, ecn)
    if not via_design:
        # A Production-only caller sees the ECN number and only the work orders their Production data access covers.
        ids = [o["id"] for o in out["orders"]]
        allowed = {i for (i,) in apply_scope(db.query(ProductionWorkOrder.id).filter(ProductionWorkOrder.id.in_(ids or [-1])),
                                             _user, ProductionWorkOrder, db)} if ids else set()
        out["orders"] = [o for o in out["orders"] if o["id"] in allowed]
    return out
