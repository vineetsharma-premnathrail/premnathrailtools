"""GET /store/reorder — items at or below their reorder point, net of what
is already on order (store/services/reorder.py), with a suggested quantity
for a one-click purchase requisition."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_feature_action, require_tab_access
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.store.services.plant_access import SCOPE_HINT, user_plant_ids
from app.modules.store.services.reorder import reorder_rows

router = APIRouter(prefix="/store/reorder", tags=["Store"])


@router.get("")
async def reorder_list(
    category: str | None = Query(None),
    due_only: bool = Query(True, description="Only items at / below their reorder point"),
    branch_id: int | None = Query(None, description="Plan one plant (material master plant views)"),
    db: Session = Depends(get_db),
    user: User = Depends(require_tab_access("store", "stock")),
    _feat: User = Depends(require_feature_action("store", "stock", "reorder", "view")),  # Reorder tab
):
    plants = user_plant_ids(db, user)  # None = every plant
    if plants is None:
        return reorder_rows(db, category=category, due_only=due_only, branch_id=branch_id)
    # Company-wide rows add up every plant's stock, so a plant-restricted user gets one plan per plant they may see.
    if branch_id is not None:
        if branch_id not in plants:
            name = next((n for (n,) in db.query(Branch.name).filter(Branch.id == branch_id)), f"#{branch_id}")
            raise HTTPException(status_code=403, detail=f"You can't plan reorders for plant {name} - it is outside your Store data access. "
                                                        f"Pick one of your own plants. {SCOPE_HINT}")
        return reorder_rows(db, category=category, due_only=due_only, branch_id=branch_id)
    rows = [r for b in sorted(plants) for r in reorder_rows(db, category=category, due_only=due_only, branch_id=b)]
    rows.sort(key=lambda r: (not r["due"], r["projected"] - (r["reorder_level"] if r["reorder_level"] is not None else (r["minimum_stock"] or 0)),
                             r["item_name"].lower(), r["plant_name"] or ""))
    return rows
