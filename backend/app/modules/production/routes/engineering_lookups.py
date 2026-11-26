"""Picker options for the PP wave-2 fields (job-work vendors on external
operations, sales order lines on work orders, job-work challans, Design
documents on document BOM lines). Served under the Production permission
for the same reason as routes/lookups.py."""
from app.core.like import like_escape
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.data_scope import apply_scope, scope_filter
from app.core.permissions import require_app_access
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.production.schemas.insights import ProductionLookupOption

router = APIRouter(
    prefix="/production/lookups", tags=["Production"],
    dependencies=[Depends(require_app_access("production"))],
)


@router.get("/vendors", response_model=list[ProductionLookupOption])
async def lookup_vendors(search: str | None = None, limit: int = Query(200, ge=1, le=2000), db: Session = Depends(get_db)):
    from app.modules.accounts.models.vendor import Vendor
    q = db.query(Vendor).filter(Vendor.status == "active")
    if search:
        like = f"%{like_escape(search.strip())}%"
        q = q.filter(Vendor.name.ilike(like, escape="\\") | Vendor.code.ilike(like, escape="\\"))
    return [ProductionLookupOption(id=v.id, label=f"{v.code} — {v.name}", code=v.code) for v in q.order_by(Vendor.name).limit(limit).all()]


@router.get("/sales-order-lines", response_model=list[ProductionLookupOption])
async def lookup_sales_order_lines(product_item_id: int | None = None, db: Session = Depends(get_db),
                                   user: User = Depends(require_app_access("production"))):
    """Lines of open sales orders (confirmed / in execution / partly delivered).
    `code` carries the sales order id. Order and customer names are shown only
    for orders whose project is inside the caller's Projects data scope (or
    that the caller created); organization-wide users see every order."""
    from sqlalchemy import select

    from app.modules.projects import access as _projects_access  # noqa: F401 — registers the Projects data scope
    from app.modules.projects.models.project import PmProject
    from app.modules.sales.models.order import SalesOrder, SalesOrderLine
    q = db.query(SalesOrderLine, SalesOrder).join(SalesOrder, SalesOrder.id == SalesOrderLine.so_id).filter(
        SalesOrder.is_deleted == False, SalesOrder.status.in_(("confirmed", "in_execution", "partially_delivered")),  # noqa: E712
    )
    project_scope = scope_filter(db, user, PmProject)
    if project_scope is not None:
        in_scope_orders = select(PmProject.sales_order_id).where(PmProject.sales_order_id.is_not(None), project_scope)
        q = q.filter(SalesOrder.id.in_(in_scope_orders) | (SalesOrder.created_by_id == user.id))
    if product_item_id:
        q = q.filter((SalesOrderLine.product_item_id == product_item_id) | (SalesOrderLine.product_item_id == None))  # noqa: E711
    out = []
    for line, so in q.order_by(SalesOrder.id.desc(), SalesOrderLine.line_number).limit(500).all():
        label = f"{so.display_number} · line {line.line_number} — {(line.description or '')[:60]}"
        if so.customer_name:
            label += f" ({so.customer_name})"
        out.append(ProductionLookupOption(id=line.id, label=label, code=str(so.id), extra=f"{line.quantity:g} {line.uom}"))
    return out


@router.get("/job-work-challans", response_model=list[ProductionLookupOption])
async def lookup_job_work_challans(vendor_id: int | None = None, db: Session = Depends(get_db),
                                   user: User = Depends(require_app_access("production"))):
    """Job-work issues from the caller's own stores / Store data scope only."""
    from app.modules.store import access as _store_access  # noqa: F401 — registers the Store data scope
    from app.modules.store.models.material_issue import StoreMaterialIssue
    from app.modules.store.services.plant_access import filter_by_location, visible_location_ids
    q = db.query(StoreMaterialIssue).filter(StoreMaterialIssue.issue_type == "job_work")
    q = filter_by_location(apply_scope(q, user, StoreMaterialIssue), StoreMaterialIssue.location_id, visible_location_ids(db, user))
    if vendor_id:
        q = q.filter(StoreMaterialIssue.vendor_id == vendor_id)
    return [ProductionLookupOption(
        id=i.id, label=f"{i.issue_number}{' · ' + i.challan_number if i.challan_number else ''} — {i.vendor_name or 'vendor'}",
        code=i.issue_number, extra=str(i.vendor_id or ""),
    ) for i in q.order_by(StoreMaterialIssue.id.desc()).limit(300).all()]


@router.get("/design-documents", response_model=list[ProductionLookupOption])
async def lookup_design_documents(search: str | None = None, db: Session = Depends(get_db),
                                  user: User = Depends(require_app_access("production"))):
    """Drawings / documents inside the caller's Design data scope only."""
    from app.modules.design.models.document import DesignDocument
    from app.modules.design import scope as _design_scope  # noqa: F401 — registers the Design data scope
    q = db.query(DesignDocument).filter(DesignDocument.is_deleted == False, DesignDocument.status != "obsolete")  # noqa: E712
    q = apply_scope(q, user, DesignDocument)
    if search:
        like = f"%{like_escape(search.strip())}%"
        q = q.filter(DesignDocument.doc_number.ilike(like, escape="\\") | DesignDocument.title.ilike(like, escape="\\"))
    return [ProductionLookupOption(id=d.id, label=f"{d.doc_number} — {d.title}", code=d.doc_number)
            for d in q.order_by(DesignDocument.doc_number).limit(500).all()]
