"""Product master: the finished products the company makes and sells, with
their applications and technical specifications.

Lives in CRM › Products (one tab, `crm:products`; moved from Sales on 2026-10-30).
The master is tab-gated, not owner-scoped: anyone who may open the tab sees every
product, like the vendor master (owner decision, 2026-10-30)."""
from app.core.like import like_escape
from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, selectinload

from app.core import visibility
from app.core.permissions import ensure_can_delete, require_tab_access, require_tab_action
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.products.models.application import ProductApplication
from app.modules.products.models.product import (
    FinishedProduct, ProductSpecification, PRODUCT_STATUSES, PRODUCT_STATUS_LABELS, PRODUCT_TYPES, PRODUCT_TYPE_LABELS,
)
from app.modules.products import numbering
from app.modules.products.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductSpecificationPayload,
)
from app.modules.store.models.item import StoreItem

router = APIRouter(prefix="/products", tags=["Products"], dependencies=[Depends(require_tab_access("crm", "products"))])

_CAN_CREATE = require_tab_action("crm", "products", "create")
_CAN_EDIT = require_tab_action("crm", "products", "edit")
# Role-wise visibility (core/features/products.py): the Type / Status values a role may pick.
VIS_KEY = "crm:products"


def _check_choices(product_type: str | None, status: str | None) -> None:
    if product_type is not None and product_type not in PRODUCT_TYPES:
        raise HTTPException(status_code=422, detail=f"Product type must be one of: {', '.join(PRODUCT_TYPE_LABELS.values())}.")
    if status is not None and status not in PRODUCT_STATUSES:
        raise HTTPException(status_code=422, detail=f"Status must be one of: {', '.join(PRODUCT_STATUS_LABELS.values())}.")


def _check_numbers(warranty_months: int | None) -> None:
    if warranty_months is not None and not 0 <= warranty_months <= 240:
        raise HTTPException(status_code=422, detail="Warranty must be between 0 and 240 months — leave it empty if there is no standard warranty.")


def _applications(db: Session, ids: list[int]) -> list[ProductApplication]:
    wanted = list(dict.fromkeys(ids))
    rows = db.query(ProductApplication).filter(ProductApplication.id.in_(wanted)).all() if wanted else []
    missing = set(wanted) - {r.id for r in rows}
    if missing:
        raise HTTPException(status_code=422, detail=f"Application(s) #{', #'.join(map(str, sorted(missing)))} no longer exist — refresh the page and pick again.")
    return rows


def _store_item(db: Session, item_id: int | None, product_id: int | None) -> None:
    if item_id is None:
        return
    if not db.get(StoreItem, item_id):
        raise HTTPException(status_code=422, detail=f"Store item #{item_id} not found — pick the finished-good item again from the list.")
    other = db.query(FinishedProduct).filter(FinishedProduct.store_item_id == item_id, FinishedProduct.id != (product_id or 0)).first()
    if other:
        raise HTTPException(status_code=409, detail=f"That store item is already linked to product {other.code} ({other.name}) — one stock item can represent only one product.")


def _specs(rows: list[ProductSpecificationPayload]) -> list[ProductSpecification]:
    out = []
    for i, s in enumerate(rows):
        parameter, value = (s.parameter or "").strip(), (s.value or "").strip()
        if not parameter and not value:
            continue
        if not parameter or not value:
            raise HTTPException(status_code=422, detail=f"Specification row {i + 1} needs both a parameter and a value (e.g. Max speed on rail = 40).")
        out.append(ProductSpecification(sort_order=len(out), parameter=parameter, value=value, unit=(s.unit or "").strip() or None))
    return out


def _out(p: FinishedProduct) -> ProductResponse:
    out = ProductResponse.model_validate(p)
    if p.store_item:
        out.store_item_code = p.store_item.item_code
        out.store_item_name = p.store_item.item_name
    out.created_by_name = p.created_by.name if p.created_by else None
    return out


def _get(db: Session, product_id: int) -> FinishedProduct:
    p = (
        db.query(FinishedProduct)
        .options(selectinload(FinishedProduct.applications), selectinload(FinishedProduct.specifications))
        .filter(FinishedProduct.id == product_id)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail=f"Product #{product_id} not found — it may have been deleted; go back to the product list.")
    return p


@router.get("/meta")
async def product_meta(db: Session = Depends(get_db), user: User = Depends(require_tab_access("crm", "products"))):
    """Every type / status with `allowed` = the user's roles offer it (never filtered: a saved
    product keeps showing its value; the form filters, the server enforces)."""
    types = visibility.allowed_values(user, VIS_KEY, "product_type")
    statuses = visibility.allowed_values(user, VIS_KEY, "status")
    return {
        # next_code: what a new product of this type would get (shown on the form, taken on save).
        "types": [{"value": k, "label": PRODUCT_TYPE_LABELS[k], "allowed": types is None or k in types,
                   "next_code": numbering.preview_code(db, k)} for k in PRODUCT_TYPES],
        "statuses": [{"value": k, "label": PRODUCT_STATUS_LABELS[k], "allowed": statuses is None or k in statuses} for k in PRODUCT_STATUSES],
    }


@router.get("/lookups/store-items")
async def lookup_store_items(search: str = "", db: Session = Depends(get_db)):
    """Store items to link as a product's finished-good stock item. Lives here
    so Product Management users don't need the Store app to pick one."""
    q = db.query(StoreItem).filter(StoreItem.status == "active")
    term = search.strip()
    if term:
        like = f"%{like_escape(term)}%"
        q = q.filter(or_(StoreItem.item_code.ilike(like, escape="\\"), StoreItem.item_name.ilike(like, escape="\\"), StoreItem.model.ilike(like, escape="\\")))
    rows = q.order_by(StoreItem.item_name).limit(30).all()
    return [{"id": r.id, "item_code": r.item_code, "item_name": r.item_name, "uom": r.uom, "hsn_sac_code": r.hsn_sac_code} for r in rows]


@router.get("", response_model=list[ProductResponse])
async def list_products(
    search: str = "", product_type: str = "", status: str = "", application_id: int | None = None,
    db: Session = Depends(get_db), _user: User = Depends(require_tab_access("crm", "products")),
):
    q = db.query(FinishedProduct).options(selectinload(FinishedProduct.applications), selectinload(FinishedProduct.specifications))
    term = search.strip()
    if term:
        like = f"%{like_escape(term)}%"
        q = q.filter(or_(FinishedProduct.code.ilike(like, escape="\\"), FinishedProduct.old_code.ilike(like, escape="\\"),
                         FinishedProduct.name.ilike(like, escape="\\"), FinishedProduct.model_number.ilike(like, escape="\\")))
    if product_type:
        q = q.filter(FinishedProduct.product_type == product_type)
    if status:
        q = q.filter(FinishedProduct.status == status)
    if application_id:
        q = q.filter(FinishedProduct.applications.any(ProductApplication.id == application_id))
    # Type, then code ascending (01, 02 … 99, 100 — shorter codes first keeps the numbers in order).
    type_order = case({t: i for i, t in enumerate(PRODUCT_TYPES)}, value=FinishedProduct.product_type, else_=len(PRODUCT_TYPES))
    return [_out(p) for p in q.order_by(type_order, func.length(FinishedProduct.code), FinishedProduct.code).all()]


@router.post("", response_model=ProductResponse)
async def create_product(payload: ProductCreate, db: Session = Depends(get_db), user: User = Depends(_CAN_CREATE)):
    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="Product name is required, e.g. RRB Sanding Vehicle.")
    _check_choices(payload.product_type, payload.status)
    visibility.ensure_option_allowed(user, VIS_KEY, "product_type", payload.product_type)
    visibility.ensure_option_allowed(user, VIS_KEY, "status", payload.status)
    _check_numbers(payload.warranty_months)
    _store_item(db, payload.store_item_id, None)
    code = numbering.next_code(db, payload.product_type)  # never typed: next number of this type
    p = FinishedProduct(
        code=code, name=name, product_type=payload.product_type, status=payload.status,
        model_number=(payload.model_number or "").strip() or None,
        short_description=(payload.short_description or "").strip() or None,
        description=(payload.description or "").strip() or None,
        technical_specification=(payload.technical_specification or "").strip() or None,
        hsn_code=(payload.hsn_code or "").strip() or None,
        uom=(payload.uom or "").strip() or "Nos",
        warranty_months=payload.warranty_months, store_item_id=payload.store_item_id, created_by_id=user.id,
    )
    p.applications = _applications(db, payload.application_ids)
    p.specifications = _specs(payload.specifications)
    db.add(p)
    db.commit()
    return _out(_get(db, p.id))


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: Session = Depends(get_db), _user: User = Depends(require_tab_access("crm", "products"))):
    return _out(_get(db, product_id))


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db), user: User = Depends(_CAN_EDIT)):
    p = _get(db, product_id)
    data = payload.model_dump(exclude_unset=True)
    _check_choices(data.get("product_type"), data.get("status"))
    # Only a CHANGED value is checked, so a product saved with a value the role no longer offers stays editable.
    for field in ("product_type", "status"):
        if data.get(field) is not None and data[field] != getattr(p, field):
            visibility.ensure_option_allowed(user, VIS_KEY, field, data[field])
    _check_numbers(data.get("warranty_months"))
    if "name" in data:
        data["name"] = (data["name"] or "").strip()
        if not data["name"]:
            raise HTTPException(status_code=422, detail="Product name can't be blank.")
    for field in ("product_type", "status"):
        if field in data and data[field] is None:
            data.pop(field)
    if "store_item_id" in data:
        _store_item(db, data["store_item_id"], p.id)
    app_ids = data.pop("application_ids", None)
    specs = data.pop("specifications", None)
    for field in ("model_number", "short_description", "description", "technical_specification", "hsn_code"):
        if field in data:
            data[field] = (data[field] or "").strip() or None
    if "uom" in data:
        data["uom"] = (data["uom"] or "").strip() or "Nos"
    if data.get("product_type") and data["product_type"] != p.product_type:
        # The code is a number within the type, so a new type means the next number of that type.
        data["code"] = numbering.next_code(db, data["product_type"])
    for k, v in data.items():
        setattr(p, k, v)
    if app_ids is not None:
        p.applications = _applications(db, app_ids)
    if specs is not None:
        p.specifications = _specs([ProductSpecificationPayload(**s) for s in specs])
    db.commit()
    return _out(_get(db, p.id))


class ProductDeleteOverride(BaseModel):
    """Optional body of DELETE /products/{id}: an ADMIN's written reason to delete a product that is no longer
    in development (core/admin_override.py)."""
    override_reason: str | None = None


def product_references(db: Session, product_id: int) -> list[str]:
    """Records that point at this product (each link would be silently cleared by a delete). Plain words."""
    from app.modules.crm.models.inquiry import Inquiry, InquiryLineItem, Quotation, QuotationLineItem
    from app.modules.crm.models.product import Product as CrmCatalogueProduct
    from app.modules.erp.models.project import Project as ErpProject
    from app.modules.rnd.models.project import RndProject
    from app.modules.sales.models.order import SalesOrderLine

    out: list[str] = []
    quots = sorted({n or f"#{qid}" for qid, n in db.query(Quotation.id, Quotation.quot_number).join(
        QuotationLineItem, QuotationLineItem.quotation_id == Quotation.id).filter(
        or_(QuotationLineItem.product_id == product_id, QuotationLineItem.application_id == product_id)).all()})
    if quots:
        out.append("quotation " + ", ".join(quots[:3]) + (" and more" if len(quots) > 3 else ""))
    inq = (db.query(Inquiry.id).filter(Inquiry.product_id == product_id).first()
           or db.query(InquiryLineItem.id).filter(InquiryLineItem.product_id == product_id).first())
    if inq:
        out.append("inquiries")
    if db.query(SalesOrderLine.id).filter(SalesOrderLine.product_id == product_id).first():
        out.append("sales order lines")
    if db.query(ErpProject.id).filter(ErpProject.product_id == product_id).first():
        out.append("machines / projects")
    if db.query(RndProject.id).filter(RndProject.product_id == product_id).first():
        out.append("R&D projects")
    if db.query(CrmCatalogueProduct.id).filter(CrmCatalogueProduct.product_id == product_id).first():
        out.append("the old CRM product catalogue")
    return out


@router.delete("/{product_id}")
async def delete_product(product_id: int, payload: ProductDeleteOverride | None = Body(None), db: Session = Depends(get_db),
                         user: User = Depends(require_tab_access("crm", "products"))):
    p = _get(db, product_id)
    ensure_can_delete(user, p, "crm", "products", "product")
    if p.status != "development":
        lock = (f"{p.code} is {PRODUCT_STATUS_LABELS.get(p.status, p.status)} — only a product still in development can be deleted. "
                "Set its status to Discontinued instead so its history is kept.")
        reason = payload.override_reason if payload else None
        if not reason:
            raise HTTPException(status_code=409, detail=lock)
        # Admin override (owner, 2026-12-10) — only while nothing refers to the product: a delete would silently
        # blank the product on every quotation / order / machine that names it, so that stays refused for everyone.
        refs = product_references(db, p.id)
        if refs:
            raise HTTPException(status_code=409, detail=(
                f"{lock} Even an admin can't delete it: {'; '.join(refs)} refer to it and would lose the link. "
                "Set it to Discontinued instead."))
        from app.core.admin_override import admin_override
        admin_override(db, user, reason=reason, lock=lock, entity_type="product", entity_id=p.id, module_key="crm",
                       action="delete", summary=f"Product {p.code} — {p.name} ({p.status}) deleted",
                       old_value={"code": p.code, "name": p.name, "status": p.status})
    db.delete(p)
    db.commit()
    return {"ok": True}
