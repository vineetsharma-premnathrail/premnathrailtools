"""Inspection lots: list / My Inspections, manual creation, results,
decision, close. All rules live in services/lots.py."""
from app.core.like import like_escape
import os

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, selectinload

from app.core import visibility
from app.core.config import settings

from app.core.data_scope import ensure_in_scope, scope_filter
from app.core.permission_registry import can_feature, can_perform, can_view_tab
from app.core.permissions import (
    GRANT_HINT, PermissionDenied, _feature_label, _tab_label, ensure_feature_action, ensure_tab_action, require_app_access,
    require_feature_action, require_tab_action,
)
from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.main.routes.auth import get_current_user
from app.modules.quality.models.characteristic import QualityCharacteristic
from app.modules.quality.models.inspection_lot import (
    QualityInspectionLot, QUALITY_LOT_STATUSES, QUALITY_LOT_OPEN_STATUSES, QUALITY_LOT_DECISION_LABELS,
)
from app.modules.quality.models.inspection_plan import QualityInspectionPlan, QUALITY_INSPECTION_TYPES
from app.modules.quality.models.first_article import QualityFirstArticle
from app.modules.quality.models.lot_attachment import QualityLotPhoto
from app.modules.quality.models.masters import QualityDefectCode
from app.modules.quality.models.ncr import QualityNcr
from app.modules.quality.schemas.inspection_lot import (
    QualityInspectionLotCreate, QualityInspectionLotResponse, QualityLotRecordResultsPayload, QualityLotAssignPayload,
    QualityLotSeverityPayload, QualityLotCertificatePayload, QualityLotDecisionPayload, QualityLotCancelPayload,
    QualityLotHeaderUpdate, QualityLotRecallPayload, QualityLotAdminReopenPayload, QualityLotPhotoUpdate,
)
from app.core.admin_override import admin_override, is_admin
from app.core.audit import record_audit
from app.modules.quality.services import authz, lots as lot_service
from app.modules.quality.services import order_project_inspection as opi
from app.modules.quality.services.lots import LotError
from app.modules.store.models.item import StoreItem
from app.modules.store.models.location import StoreLocation

def _quality_users_only(request: Request, user: User = Depends(get_current_user)) -> User:
    """Quality checks and decisions belong to the Quality module (separate from Store): someone with no Quality
    access at all — e.g. a Store-only user — is refused with the reason and the fix, before any lot is read or changed."""
    if "quality" not in user.get_apps():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            detail = ("Quality decisions are made in the Quality module by Quality users — "
                      "ask an admin to give you Quality › Inspection Lots access.")
        else:
            detail = ("Inspection lots belong to the Quality module — ask an admin to give you Quality › Inspection Lots access. "
                      "Store sees the quality status of each GRN line on the GRN itself.")
        raise PermissionDenied(detail, "quality:inspection_lots:view")
    return user


router = APIRouter(prefix="/quality/inspection-lots", tags=["Quality"], dependencies=[Depends(_quality_users_only)])

_CAN_CREATE = require_tab_action("quality", "inspection_lots", "create")
_CAN_EDIT = require_tab_action("quality", "inspection_lots", "edit")
# Role-wise visibility key of the manual lot form (core/features/quality.py): the
# Inspection type values a role may raise by hand are also enforced here.
LOT_VISIBILITY_KEY = "quality:inspection_lots"


def _to_responses(db: Session, lots: list[QualityInspectionLot], detail: bool = False) -> list[QualityInspectionLotResponse]:
    if not lots:
        return []
    uids = set()
    for l in lots:
        uids |= {l.assigned_to_id, l.results_recorded_by_id, l.decided_by_id}
        if detail:
            uids |= {r.recorded_by_id for r in l.results}
    uids.discard(None)
    users = {u.id: u.name or u.email for u in db.query(User).filter(User.id.in_(uids)).all()} if uids else {}
    locs = {x.id: x.name for x in db.query(StoreLocation).filter(StoreLocation.id.in_({l.location_id for l in lots} - {None})).all()}
    plans = {p.id: p.plan_number for p in db.query(QualityInspectionPlan).filter(QualityInspectionPlan.id.in_({l.plan_id for l in lots} - {None})).all()}
    codes = {c.id: f"{c.code} — {c.name}" for c in db.query(QualityDefectCode).all()} if detail else {}
    specs = {c.id: c.description for c in db.query(QualityCharacteristic).filter(QualityCharacteristic.id.in_(
        {r.characteristic_id for l in lots for r in l.results} or {-1})).all()} if detail else {}
    links = opi.link_display(db, lots)
    out = []
    for l in lots:
        resp = QualityInspectionLotResponse.model_validate(l)
        link = links.get(l.id) or {}
        resp.op_number, resp.element_no = link.get("op_number"), link.get("element_no")
        resp.element_label, resp.so_number = link.get("element_label"), link.get("so_number")
        resp.location_name = locs.get(l.location_id)
        resp.plan_number = plans.get(l.plan_id)
        resp.assigned_to_name = users.get(l.assigned_to_id)
        resp.results_recorded_by_name = users.get(l.results_recorded_by_id)
        resp.decided_by_name = users.get(l.decided_by_id)
        resp.age_days = lot_service.lot_age_days(l)
        resp.failed_count = sum(1 for r in l.results if r.result == "fail")
        resp.critical_failed = any(r.result == "fail" and r.classification == "critical" for r in l.results)
        if detail:
            for r in resp.results:
                r.defect_code_label = codes.get(r.defect_code_id)
                r.recorded_by_name = users.get(r.recorded_by_id)
                r.specification = specs.get(r.characteristic_id)
            resp.ncrs = [{"id": n.id, "ncr_number": n.ncr_number, "status": n.status, "severity": n.severity, "quantity": n.quantity}
                         for n in db.query(QualityNcr).filter(QualityNcr.lot_id == l.id, QualityNcr.is_deleted == False).all()]  # noqa: E712
            photo_users = {}
            photos = db.query(QualityLotPhoto).filter(QualityLotPhoto.lot_id == l.id).order_by(QualityLotPhoto.id).all()
            for ph in photos:
                if ph.uploaded_by_id and ph.uploaded_by_id not in photo_users:
                    photo_users[ph.uploaded_by_id] = users.get(ph.uploaded_by_id) or next(
                        (u.name or u.email for u in db.query(User).filter(User.id == ph.uploaded_by_id)), None)
            resp.photos = [{"id": ph.id, "result_id": ph.result_id, "file_name": ph.file_name, "caption": ph.caption,
                            "uploaded_by_id": ph.uploaded_by_id, "uploaded_by_name": photo_users.get(ph.uploaded_by_id), "created_at": ph.created_at} for ph in photos]
            fai = db.query(QualityFirstArticle).filter(QualityFirstArticle.lot_id == l.id).first()
            resp.first_article = {"id": fai.id, "fai_number": fai.fai_number, "status": fai.status, "trigger": fai.trigger} if fai else None
            if l.source_type == "work_order_operation":
                from app.modules.production.models.work_order import ProductionWorkOrder, ProductionWorkOrderOperation
                op = db.query(ProductionWorkOrderOperation).filter(ProductionWorkOrderOperation.quality_lot_id == l.id).first()
                wo = db.query(ProductionWorkOrder).filter(ProductionWorkOrder.id == op.work_order_id).first() if op else None
                resp.gate = {"work_order_id": wo.id, "wo_number": wo.wo_number, "operation": f"{op.sequence} {op.operation_name}"} if wo else None
        else:
            resp.results = []
        out.append(resp)
    return out


def _may_pick_up_lots(user: User) -> bool:
    """Inspectors who may take an unassigned open lot from My Inspections:
    Edit on Inspection Lots or on My Inspections, or the Inspection results
    feature (owner, 2026-11-14 — the matrix tick decides)."""
    return (can_perform(user, "quality", "inspection_lots", "edit") or can_perform(user, "quality", "my_inspections", "edit")
            or can_feature(user, "quality", "inspection_lots", "results", "edit"))


def _pickup_expr():
    """Open lots nobody is assigned to yet — anyone who inspects may pick them up."""
    return QualityInspectionLot.assigned_to_id.is_(None) & QualityInspectionLot.status.in_(QUALITY_LOT_OPEN_STATUSES)


def _is_pickup(lot: QualityInspectionLot) -> bool:
    return lot.assigned_to_id is None and lot.status in QUALITY_LOT_OPEN_STATUSES


def _get_or_404(db: Session, lot_id: int, user: User | None = None, lock: bool = False) -> QualityInspectionLot:
    q = db.query(QualityInspectionLot).options(selectinload(QualityInspectionLot.results)).filter(QualityInspectionLot.id == lot_id)
    lot = (q.with_for_update() if lock else q).first()
    if not lot:
        raise HTTPException(status_code=404, detail=f"Inspection lot #{lot_id} not found — it may have been removed. Reload the list.")
    if user is not None and not (_is_pickup(lot) and _may_pick_up_lots(user)):
        ensure_in_scope(db, user, lot)
    return lot


def _ensure_lot_work(user: User, lot: QualityInspectionLot, feature: tuple[str, str] | None = None) -> None:
    """Inspector work on a lot (start, attach checklist, sampling, test
    certificate, results). Allowed by Inspection Lots › Edit (or the given
    Inspection Lots feature), OR by My Inspections › Edit for a lot assigned
    to the user or still unassigned (pickup) — owner, 2026-11-14."""
    if feature:
        if can_feature(user, "quality", "inspection_lots", feature[0], feature[1]):
            return
    elif can_perform(user, "quality", "inspection_lots", "edit"):
        return
    if can_perform(user, "quality", "my_inspections", "edit") and (lot.assigned_to_id == user.id or _is_pickup(lot)):
        return
    if feature:
        what = f"Quality › Inspection Lots › {_feature_label('quality', 'inspection_lots', feature[0])} › {feature[1].capitalize()}"
        key = f"quality:inspection_lots.{feature[0]}:{feature[1]}"
    else:
        what, key = "Quality › Inspection Lots › Edit", "quality:inspection_lots:edit"
    raise PermissionDenied(
        f"You need {what} to work on lot {lot.lot_number} — or My Inspections › Edit when the lot is assigned to you "
        f"or not yet assigned to anyone. {GRANT_HINT}", key)


def _detail(db: Session, lot_id: int) -> QualityInspectionLotResponse:
    db.expire_all()
    return _to_responses(db, [_get_or_404(db, lot_id)], detail=True)[0]


def _run(db: Session, fn):
    try:
        result = fn()
    except LotError as e:
        db.rollback()
        raise HTTPException(status_code=e.status, detail=str(e))
    db.commit()
    return result


@router.get("/meta")
async def lots_meta(user: User = Depends(require_app_access("quality"))):
    from app.core.features.quality import MANUAL_LOT_TYPE_LABELS
    # inspection_types: the kinds a person may raise by hand, each flagged `allowed` for this
    # user (a role's Visibility rule may offer only some). Never filtered.
    allowed = visibility.allowed_values(user, LOT_VISIBILITY_KEY, "inspection_type")
    return {"statuses": list(QUALITY_LOT_STATUSES),
            "decisions": [{"value": k, "label": v} for k, v in QUALITY_LOT_DECISION_LABELS.items()],
            "inspection_types": [{"value": v, "label": l, "allowed": allowed is None or v in allowed}
                                 for v, l in MANUAL_LOT_TYPE_LABELS.items()]}


def _ensure_lot_list_view(user: User, *, mine: bool, inspection_type: str | None, status_filter: str | None) -> None:
    """The lot list is shared by Inspection Lots, My Inspections (mine), In-process (in_process lots)
    and the final-lot picker of a New Inspection Call (decided lots): 'View' on any of the tabs that
    asked for it (matrix cleanup 2026-11-03 — those tabs were checked only at app level before)."""
    tabs = ["inspection_lots"]
    if mine:
        tabs.append("my_inspections")
    if inspection_type == "in_process":
        tabs.append("in_process_inspection")
    if status_filter == "decision_made":
        tabs.append("inspection_calls")
    if any(can_view_tab(user, "quality", t) for t in tabs):
        return
    names = " or ".join(f"Quality › {_tab_label('quality', t)}" for t in tabs)
    raise PermissionDenied(f"You don't have 'View' permission on {names}. {GRANT_HINT}", f"quality:{tabs[-1]}:view")


# The dashboard cards, as a list filter: the same meaning as the KPIs in routes/dashboard.py.
LOT_VIEWS = ("waiting", "in_inspection", "overdue", "decided_month", "rejected_month")


def _apply_view(db: Session, q, view: str):
    from datetime import date, timedelta
    from app.modules.quality.services.settings import get_setting
    M = QualityInspectionLot
    if view in ("waiting", "in_inspection", "overdue"):
        q = q.filter(M.status.in_(QUALITY_LOT_OPEN_STATUSES))
        if view == "in_inspection":
            q = q.filter(M.status == "in_inspection")
        elif view == "overdue":
            q = q.filter(M.lot_date < date.today() - timedelta(days=int(get_setting(db, "lot_waiting_days"))))
        return q
    q = q.filter(M.decision.isnot(None), M.lot_date >= date.today().replace(day=1), M.source_type != "ncr")
    return q.filter(M.rejected_qty > 0) if view == "rejected_month" else q


@router.get("", response_model=list[QualityInspectionLotResponse])
async def list_lots(
    status_filter: str | None = Query(None, alias="status"), inspection_type: str | None = None,
    mine: bool = False, open_only: bool = False, search: str | None = None, view: str | None = None,
    order_project_id: int | None = None, order_project_element_id: int | None = None,
    db: Session = Depends(get_db), user: User = Depends(require_app_access("quality")),
):
    _ensure_lot_list_view(user, mine=mine, inspection_type=inspection_type, status_filter=status_filter)
    if view is not None and view not in LOT_VIEWS:
        raise HTTPException(status_code=422, detail=f"Unknown lot view '{view}' — use one of: {', '.join(LOT_VIEWS)}.")
    q = db.query(QualityInspectionLot).options(selectinload(QualityInspectionLot.results))
    scope = scope_filter(db, user, QualityInspectionLot)
    if scope is not None:
        # My Inspections: unassigned open lots are open to every inspector to
        # pick up, whatever their data scope (owner, 2026-11-14).
        q = q.filter(scope | _pickup_expr() if mine and _may_pick_up_lots(user) else scope)
    if status_filter:
        q = q.filter(QualityInspectionLot.status == status_filter)
    if open_only:
        q = q.filter(QualityInspectionLot.status.in_(QUALITY_LOT_OPEN_STATUSES))
    if inspection_type:
        q = q.filter(QualityInspectionLot.inspection_type == inspection_type)
    if order_project_id:
        q = q.filter(QualityInspectionLot.order_project_id == order_project_id)
    if order_project_element_id:
        q = q.filter(QualityInspectionLot.order_project_element_id == order_project_element_id)
    if view:
        q = _apply_view(db, q, view)
    if mine:
        # My Inspections: assigned to me, plus unassigned open lots anyone can pick up.
        q = q.filter(QualityInspectionLot.status.in_(QUALITY_LOT_OPEN_STATUSES)).filter(
            (QualityInspectionLot.assigned_to_id == user.id) | (QualityInspectionLot.assigned_to_id.is_(None)))
    if search:
        like = f"%{like_escape(search)}%"
        q = q.filter(QualityInspectionLot.lot_number.ilike(like, escape="\\") | QualityInspectionLot.item_name.ilike(like, escape="\\")
                     | QualityInspectionLot.source_reference.ilike(like, escape="\\") | QualityInspectionLot.vendor_name.ilike(like, escape="\\"))
    return _to_responses(db, q.order_by(QualityInspectionLot.id.desc()).limit(500).all())


@router.post("", response_model=QualityInspectionLotResponse)
async def create_manual_lot(payload: QualityInspectionLotCreate, db: Session = Depends(get_db), user: User = Depends(_CAN_CREATE)):
    if payload.inspection_type not in QUALITY_INSPECTION_TYPES:
        raise HTTPException(status_code=422, detail=f"Invalid inspection type '{payload.inspection_type}'.")
    if payload.inspection_type in ("incoming",):
        raise HTTPException(status_code=422, detail="Incoming lots are created automatically by the GRN for items flagged 'inspection on receipt' — record the GRN in Store instead.")
    if payload.inspection_type == "first_article":
        raise HTTPException(status_code=422, detail="A first article lot is opened automatically by the first receipt of an item from a vendor when first-article control is on "
                                                    "(Quality settings › Inspection rules) — it can't be raised by hand here.")
    visibility.ensure_option_allowed(user, LOT_VISIBILITY_KEY, "inspection_type", payload.inspection_type)
    item = db.query(StoreItem).filter(StoreItem.id == payload.item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail=f"Item #{payload.item_id} isn't in the Item Master.")
    if payload.take_from_free and not payload.location_id:
        raise HTTPException(status_code=422, detail="Pick the store whose Free stock should be held for this inspection.")
    if payload.location_id and not db.query(StoreLocation.id).filter(StoreLocation.id == payload.location_id).first():
        raise HTTPException(status_code=404, detail=f"Store #{payload.location_id} not found")
    if payload.assigned_to_id:
        # Naming the inspector on a new lot = Inspection Lots › Assign inspector › Create.
        ensure_feature_action(user, "quality", "inspection_lots", "assign", "create")
    authz.ensure_may_assign(db, user, authz.LOT_INSPECTOR_RULE, payload.assigned_to_id)
    try:
        op_project, op_element = opi.resolve_link(db, payload.order_project_id, payload.order_project_element_id)
    except opi.LinkError as e:
        raise HTTPException(status_code=e.status, detail=str(e))
    lot = _run(db, lambda: lot_service.create_lot(
        db, inspection_type=payload.inspection_type, source_type="manual", item=item, quantity=payload.quantity,
        location_id=payload.location_id if payload.take_from_free else None, user_id=user.id,
        source_reference=payload.source_reference, batch_number=payload.batch_number, vendor_name=payload.vendor_name,
        assigned_to_id=payload.assigned_to_id, remarks=payload.remarks, take_from_free=payload.take_from_free,
        order_project_id=op_project.id if op_project else None, order_project_element_id=op_element.id if op_element else None,
    ))
    return _detail(db, lot.id)


@router.get("/{lot_id}", response_model=QualityInspectionLotResponse)
async def get_lot(lot_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    _get_or_404(db, lot_id, user)
    return _detail(db, lot_id)


XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/{lot_id}/report.xlsx")
async def lot_report_xlsx(lot_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    """Inspection report of the lot in the ISO format F/STR/01 (Excel). Needs Print on Quality › Inspection Lots
    and the lot to be in the user's data scope (same check as the lot page)."""
    from app.modules.quality.services import inspection_report
    ensure_tab_action(user, "quality", "inspection_lots", "print")
    lot = _get_or_404(db, lot_id, user)
    content = inspection_report.build_xlsx(inspection_report.collect(db, lot))
    return Response(content=content, media_type=XLSX_MEDIA_TYPE, headers={
        "Content-Disposition": f'attachment; filename="{inspection_report.report_filename(lot.lot_number)}"', "Cache-Control": "no-store"})


@router.post("/{lot_id}/refresh-plan",response_model=QualityInspectionLotResponse)
async def refresh_plan(lot_id: int, db: Session = Depends(get_db), _user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, _user, lock=True)
    _ensure_lot_work(_user, lot)
    _run(db, lambda: lot_service.refresh_plan(db, lot))
    return _detail(db, lot_id)


@router.post("/{lot_id}/sampling", response_model=QualityInspectionLotResponse)
async def set_sampling(lot_id: int, payload: QualityLotSeverityPayload, db: Session = Depends(get_db), _user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, _user, lock=True)
    _ensure_lot_work(_user, lot)
    _run(db, lambda: lot_service.set_sampling_severity(db, lot, payload.sampling_severity))
    return _detail(db, lot_id)


@router.post("/{lot_id}/assign", response_model=QualityInspectionLotResponse)
async def assign_lot(lot_id: int, payload: QualityLotAssignPayload, db: Session = Depends(get_db),
                     user: User = Depends(require_feature_action("quality", "inspection_lots", "assign", "edit"))):
    # Assigning / reassigning the inspector = the Assign inspector feature (Edit), not the tab's Edit.
    lot = _get_or_404(db, lot_id, user, lock=True)
    authz.ensure_may_assign(db, user, authz.LOT_INSPECTOR_RULE, payload.user_id, lot.assigned_to_id)
    _run(db, lambda: lot_service.assign(db, lot, payload.user_id, user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/start", response_model=QualityInspectionLotResponse)
async def start_lot(lot_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _ensure_lot_work(user, lot)
    _run(db, lambda: lot_service.start(db, lot, user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/results", response_model=QualityInspectionLotResponse)
async def record_results(lot_id: int, payload: QualityLotRecordResultsPayload, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _ensure_lot_work(user, lot, ("results", "edit"))
    _run(db, lambda: lot_service.record_results(db, lot, [e.model_dump() for e in payload.entries], user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/submit-results", response_model=QualityInspectionLotResponse)
async def submit_results(lot_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _ensure_lot_work(user, lot, ("results", "submit"))
    _run(db, lambda: lot_service.submit_results(db, lot, user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/test-certificate", response_model=QualityInspectionLotResponse)
async def set_certificate(lot_id: int, payload: QualityLotCertificatePayload, db: Session = Depends(get_db), _user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, _user, lock=True)
    _ensure_lot_work(_user, lot)
    _run(db, lambda: lot_service.set_test_certificate(db, lot, payload.received, payload.reference))
    return _detail(db, lot_id)


@router.post("/{lot_id}/decision", response_model=QualityInspectionLotResponse)
async def usage_decision(lot_id: int, payload: QualityLotDecisionPayload, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    ensure_feature_action(user, "quality", "inspection_lots", "usage_decision", "approve")
    lot = _get_or_404(db, lot_id, user, lock=True)
    _run(db, lambda: lot_service.decide(
        db, lot, decision=payload.decision, user=user, accepted_qty=payload.accepted_qty, rejected_qty=payload.rejected_qty,
        deviation_reference=payload.deviation_reference, remarks=payload.remarks,
    ))
    return _detail(db, lot_id)


@router.post("/{lot_id}/close", response_model=QualityInspectionLotResponse)
async def close_lot(lot_id: int, db: Session = Depends(get_db), user: User = Depends(_CAN_EDIT)):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _run(db, lambda: lot_service.close(db, lot, user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/cancel", response_model=QualityInspectionLotResponse)
async def cancel_lot(lot_id: int, payload: QualityLotCancelPayload, db: Session = Depends(get_db), user: User = Depends(_CAN_EDIT)):
    lot = _get_or_404(db, lot_id, user, lock=True)
    override = False
    if lot.status in QUALITY_LOT_OPEN_STATUSES and lot_service.cancel_needs_override(lot):
        # ERP lock: only manual lots are cancelled. An admin may still cancel a GRN / work order / gate lot with no stock behind it.
        admin_override(db, user, reason=payload.override_reason or payload.reason, lock=lot_service.CANCEL_LOCK,
                       entity_type="quality_inspection_lot", entity_id=lot.id, module_key="quality", action="cancel",
                       summary=f"Inspection lot {lot.lot_number} ({lot.source_type.replace('_', ' ')}) cancelled",
                       old_value={"status": lot.status})
        override = True
    _run(db, lambda: lot_service.cancel(db, lot, user, payload.reason, admin_override_ok=override))
    return _detail(db, lot_id)


# ---------------------------------------------------------------------------
# Corrections (2026-12-10): lot details, clearing a result row, sending results
# back, admin reopen of a decided lot.
# ---------------------------------------------------------------------------

@router.patch("/{lot_id}", response_model=QualityInspectionLotResponse)
async def update_lot_header(lot_id: int, payload: QualityLotHeaderUpdate, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _ensure_lot_work(user, lot, ("lot_details", "edit"))
    changes = _run(db, lambda: _header_and_audit(db, lot, payload.model_dump(exclude_unset=True), user))
    if not changes:
        raise HTTPException(status_code=422, detail="Nothing changed — edit the quantity, batch, vendor or remarks, then save.")
    return _detail(db, lot_id)


def _header_and_audit(db: Session, lot: QualityInspectionLot, data: dict, user: User) -> dict:
    changes = lot_service.update_header(db, lot, data, user)
    if changes:
        record_audit(db, entity_type="quality_inspection_lot", entity_id=lot.id, action="update", module_key="quality",
                     summary=f"Lot {lot.lot_number} details corrected: {', '.join(k.replace('_', ' ') for k in changes)}",
                     old_value={k: v[0] for k, v in changes.items()}, new_value={k: v[1] for k, v in changes.items()}, user_id=user.id)
    return changes


@router.post("/{lot_id}/results/{result_id}/clear", response_model=QualityInspectionLotResponse)
async def clear_result(lot_id: int, result_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    _ensure_lot_work(user, lot, ("results", "edit"))
    _run(db, lambda: lot_service.clear_result(db, lot, result_id, user))
    return _detail(db, lot_id)


@router.post("/{lot_id}/recall-results", response_model=QualityInspectionLotResponse)
async def recall_results(lot_id: int, payload: QualityLotRecallPayload, db: Session = Depends(get_db),
                         user: User = Depends(require_app_access("quality"))):
    # The inspector's lead (Inspection Lots › Send results back › Approve) or an admin (admins hold no approve grant).
    if not is_admin(user):
        ensure_feature_action(user, "quality", "inspection_lots", "recall_results", "approve")
    lot = _get_or_404(db, lot_id, user, lock=True)

    def _do():
        lot_service.recall_results(db, lot, user, payload.reason)
        record_audit(db, entity_type="quality_inspection_lot", entity_id=lot.id, action="recall_results", module_key="quality",
                     summary=f"Results of lot {lot.lot_number} sent back to inspection. Reason: {payload.reason.strip()}", user_id=user.id)
    _run(db, _do)
    return _detail(db, lot_id)


@router.post("/{lot_id}/admin-reopen", response_model=QualityInspectionLotResponse)
async def admin_reopen_lot(lot_id: int, payload: QualityLotAdminReopenPayload, db: Session = Depends(get_db),
                           user: User = Depends(require_app_access("quality"))):
    lot = _get_or_404(db, lot_id, user, lock=True)
    lock = (f"Lot {lot.lot_number} is decided — a decision is final. Correct it with a re-inspection lot or an NCR.")
    # Refuse first (for everyone, admin included) when the decision can't be reversed cleanly.
    problem = lot_service.reopen_problem(db, lot)
    if problem:
        raise HTTPException(status_code=409, detail=problem)
    reason = admin_override(db, user, reason=payload.override_reason, lock=lock, entity_type="quality_inspection_lot",
                            entity_id=lot.id, module_key="quality", action="reopen",
                            summary=f"Usage decision of lot {lot.lot_number} reopened",
                            old_value={"decision": lot.decision, "accepted_qty": lot.accepted_qty, "rejected_qty": lot.rejected_qty})

    def _do():
        lot_service.admin_reopen(db, lot, user)
        lot.remarks = ((lot.remarks or "") + f"\nDecision reopened by admin {user.name or user.email}: {reason}").strip()
    _run(db, _do)
    return _detail(db, lot_id)


# ---------------------------------------------------------------------------
# Photos (Phase 2) — SharePoint, served back through the app
# ---------------------------------------------------------------------------

MAX_PHOTO_BYTES = 8 * 1024 * 1024


def _require_sharepoint() -> None:
    if not settings.SHAREPOINT_SITE_ID:
        raise HTTPException(status_code=503, detail="Photo storage (SharePoint) isn't configured on the server — ask the admin to set SHAREPOINT_SITE_ID.")


@router.post("/{lot_id}/photos", response_model=QualityInspectionLotResponse)
async def upload_photos(
    lot_id: int, files: list[UploadFile] = File(...), result_id: int | None = Form(None), caption: str | None = Form(None),
    db: Session = Depends(get_db), user: User = Depends(require_feature_action("quality", "inspection_lots", "photos", "create")),
):
    from app.utils.sharepoint import upload_file_to_sharepoint, sanitize_folder_name
    lot = _get_or_404(db, lot_id, user)
    if lot.status not in QUALITY_LOT_OPEN_STATUSES:
        raise HTTPException(status_code=409, detail=f"Lot {lot.lot_number} is {lot.status.replace('_', ' ')} — photos are part of the record "
                                                    "once the decision is made, so they can only be added while the lot is open.")
    if result_id is not None and result_id not in {r.id for r in lot.results}:
        raise HTTPException(status_code=422, detail=f"Result row #{result_id} doesn't belong to lot {lot.lot_number}.")
    for f in files:
        if not f.content_type or not f.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail=f"'{f.filename}' isn't an image — upload JPG, PNG or WEBP photos.")
        f.file.seek(0, os.SEEK_END)
        size = f.file.tell()
        f.file.seek(0)
        if size > MAX_PHOTO_BYTES:
            raise HTTPException(status_code=400, detail=f"'{f.filename}' is {size / 1024 / 1024:.1f} MB — keep photos under 8 MB (resize and try again).")
    _require_sharepoint()
    folder = f"{sanitize_folder_name(settings.SHAREPOINT_FOLDER or 'ERP-media')}/Quality/Inspection-Lots/{sanitize_folder_name(lot.lot_number)}"
    for f in files:
        f.file.seek(0, os.SEEK_END)
        size = f.file.tell()
        f.file.seek(0)
        uploaded = await upload_file_to_sharepoint(settings.SHAREPOINT_SITE_ID, folder, f)
        db.add(QualityLotPhoto(lot_id=lot.id, result_id=result_id, file_name=f.filename or "photo", file_path=uploaded["path"],
                               content_type=f.content_type, file_size=size, caption=(caption or "").strip() or None,
                               uploaded_by_id=user.id))
    db.commit()
    return _detail(db, lot_id)


@router.get("/{lot_id}/photos/{photo_id}")
async def get_photo(lot_id: int, photo_id: int, db: Session = Depends(get_db), user: User = Depends(require_app_access("quality"))):
    # A lot opens for every Quality user in scope (My Inspections, NCR / FAI
    # links), so the photos switch binds roles that hold the Inspection Lots tab.
    if can_view_tab(user, "quality", "inspection_lots"):
        ensure_feature_action(user, "quality", "inspection_lots", "photos", "view")
    from app.utils.sharepoint import download_file_content
    _get_or_404(db, lot_id, user)
    ph = db.query(QualityLotPhoto).filter(QualityLotPhoto.id == photo_id, QualityLotPhoto.lot_id == lot_id).first()
    if not ph:
        raise HTTPException(status_code=404, detail="Photo not found — it may have been removed. Refresh the page.")
    _require_sharepoint()
    content, content_type = await download_file_content(settings.SHAREPOINT_SITE_ID, ph.file_path)
    return Response(content=content, media_type=ph.content_type or content_type,
                    headers={"Content-Disposition": f'inline; filename="{ph.file_name}"', "Cache-Control": "private, max-age=3600"})


@router.patch("/{lot_id}/photos/{photo_id}", response_model=QualityInspectionLotResponse)
async def update_photo(lot_id: int, photo_id: int, payload: QualityLotPhotoUpdate, db: Session = Depends(get_db),
                       user: User = Depends(require_feature_action("quality", "inspection_lots", "photos", "edit"))):
    lot = _get_or_404(db, lot_id, user)
    ph = db.query(QualityLotPhoto).filter(QualityLotPhoto.id == photo_id, QualityLotPhoto.lot_id == lot_id).first()
    if not ph:
        raise HTTPException(status_code=404, detail="Photo not found — it may have been removed. Refresh the page.")
    if lot.status not in QUALITY_LOT_OPEN_STATUSES:
        raise HTTPException(status_code=409, detail=f"Lot {lot.lot_number} is decided — its photos are part of the record and can't be changed.")
    if ph.uploaded_by_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the person who added the photo (or an admin) can change its caption or characteristic.")
    data = payload.model_dump(exclude_unset=True)
    if "result_id" in data and data["result_id"] is not None and data["result_id"] not in {r.id for r in lot.results}:
        raise HTTPException(status_code=422, detail=f"Result row #{data['result_id']} doesn't belong to lot {lot.lot_number}.")
    if "caption" in data:
        ph.caption = ((data["caption"] or "").strip() or None)
        if ph.caption:
            ph.caption = ph.caption[:255]
    if "result_id" in data:
        ph.result_id = data["result_id"]
    db.commit()
    return _detail(db, lot_id)


@router.delete("/{lot_id}/photos/{photo_id}", response_model=QualityInspectionLotResponse)
async def delete_photo(lot_id: int, photo_id: int, db: Session = Depends(get_db), user: User = Depends(require_feature_action("quality", "inspection_lots", "photos", "delete"))):
    lot = _get_or_404(db, lot_id, user)
    ph = db.query(QualityLotPhoto).filter(QualityLotPhoto.id == photo_id, QualityLotPhoto.lot_id == lot_id).first()
    if not ph:
        raise HTTPException(status_code=404, detail="Photo not found — it may have been removed already. Refresh the page.")
    if lot.status not in QUALITY_LOT_OPEN_STATUSES:
        raise HTTPException(status_code=409, detail=f"Lot {lot.lot_number} is decided — its photos are part of the record and can't be removed.")
    if ph.uploaded_by_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the person who added the photo (or an admin) can remove it.")
    db.delete(ph)
    db.commit()
    try:
        from app.utils.sharepoint import delete_file_from_sharepoint
        await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, ph.file_path)
    except HTTPException:
        pass  # record is gone; a stray file in SharePoint is harmless
    return _detail(db, lot_id)
