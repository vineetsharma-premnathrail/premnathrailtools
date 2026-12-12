"""Purchase Requisitions — Excel export and CSV/Excel import.

Registered BEFORE the main /p2p/requests router (main.py) so /export and
/import aren't swallowed by GET /p2p/requests/{pr_id}.

Export: exactly the ticked requisitions (ids), or every one the user can see
narrowed to a From–To range on the request date. One row per item line.
Import: rows grouped by `pr_ref` become one requisition each, created through
the same path as the New PR form (approved through the "Purchase requisition"
approval workflow, Organization › Approval Workflows)."""
from app.core.like import like_escape
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.core import visibility
from app.core.permission_registry import can_view_tab
from app.core.permissions import ensure_tab_action, require_app_access, require_tab_action
from app.core.import_limits import read_import_upload
from app.db.session import get_db
from app.modules.erp.importing import (
    check_date_range, check_rows, csv_template, in_range, norm_header, parse_date, parse_export_ids, parse_number, read_rows,
    text,
)
from app.core.priority import map_legacy_priority
from app.modules.main.models.user import User
from app.modules.p2p.pricing import sees_prices
from app.modules.store.models.item import StoreItem
from app.modules.p2p.models.p2p_request import (
    P2P_CATEGORIES, P2P_PROJECT_TYPES, P2P_REQUIREMENT_TYPES, P2PRequest,
)
from app.modules.p2p.models.p2p_request_approval import P2PRequestApproval
from app.modules.p2p.access import scope_prs
from app.modules.p2p.pr_export import build_requisitions_xlsx
from app.modules.p2p.approvals import engine_party_pr_ids
from app.modules.p2p.routes.p2p_requests import (
    _is_po_approver, _requester_or_purchase, _sees_every_pr, create_p2p_request,
)
from app.modules.p2p.schemas.p2p_request import P2PRequestCreate, P2PRequestItemPayload

router = APIRouter(prefix="/p2p/requests", tags=["P2P"])


def _visible(db: Session, user: User):
    q = db.query(P2PRequest).options(selectinload(P2PRequest.items))
    if not (user.role == "admin" or _sees_every_pr(user) or _is_po_approver(user)):
        mine = db.query(P2PRequestApproval.p2p_request_id).filter(P2PRequestApproval.approver_id == user.id)
        q = q.filter(or_(P2PRequest.requested_by_id == user.id, P2PRequest.id.in_(mine),
                         P2PRequest.id.in_(engine_party_pr_ids(user))))
    # Drafts are private to whoever raised them.
    q = q.filter((P2PRequest.status != "draft") | (P2PRequest.requested_by_id == user.id))
    # Data scope (Organization › Role & Permissions › Data access) on top.
    return scope_prs(q, db, user)


@router.get("/export")
def export_requisitions(
    ids: str | None = None,
    status: str | None = None,
    category_code: str | None = None,
    search: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(_requester_or_purchase),
):
    ensure_tab_action(user, "p2p", "purchase_requisitions", "export")
    selected = parse_export_ids(ids, "requisitions")
    check_date_range(date_from, date_to)
    q = _visible(db, user)
    if selected is not None:
        prs = q.filter(P2PRequest.id.in_(selected)).all()
        if not prs:
            raise HTTPException(status_code=404, detail="None of the selected requisitions exist or are visible to you — refresh the list.")
    else:
        if status:
            q = q.filter(P2PRequest.status == status)
        if category_code:
            q = q.filter(P2PRequest.category_code == category_code)
        if search and search.strip():
            like = f"%{like_escape(search.strip())}%"
            q = q.filter(or_(P2PRequest.p2p_number.ilike(like, escape="\\"), P2PRequest.project_label.ilike(like, escape="\\"), P2PRequest.department.ilike(like, escape="\\")))
        prs = [p for p in q.all() if in_range(p.request_date, date_from, date_to)]
    # PR numbers ascending (app standard for coded lists).
    prs.sort(key=lambda p: p.p2p_number)
    # Prices (PO rate / value) only for a caller who holds the Prices switch (same rule as the requisition page, which uses
    # Purchase Requisitions, or Purchase Orders for a caller who only reaches requisitions through that tab).
    show_prices = sees_prices(user, "purchase_requisitions" if can_view_tab(user, "p2p", "purchase_requisitions") else "purchase_orders")
    # One row per requisition with all its details, its lines grouped under it (p2p/pr_export.py, owner 2026-12-01).
    return build_requisitions_xlsx(db, prs, show_prices)


IMPORT_COLUMNS = [
    ("pr_ref", "PR Ref *"), ("category_code", "Category Code *"), ("project_type", "Project Type *"), ("project", "Project *"),
    ("required_date", "Required By"), ("requirement_type", "Requirement Type"), ("priority", "Priority"), ("remarks", "Remarks"),
    # The item is identified by its Item Master code — name, part code, unit and
    # category come from the master (a new item is added there first).
    ("item_code", "Item Code *"), ("make", "Make"), ("quantity", "Quantity *"),
    ("project_inhouse", "Project / Inhouse *"), ("ship_to", "Ship To"),
]


# The registry declares no 'import' action on Purchase Requisitions — an
# import raises requisitions, so it is gated on 'Create' (each group then goes
# through create_p2p_request, which checks it again).
@router.get("/import/template")
def import_template(_user: User = Depends(require_tab_action("p2p", "purchase_requisitions", "create"))):
    codes = ", ".join(P2P_CATEGORIES)
    return csv_template(IMPORT_COLUMNS, [
        ["PR-A", "RAW", "existing", "RRV-101 — Tower Car", "15-11-2026", "Material", "medium", f"Category codes: {codes}",
         "RM-00012", "SAIL", "250", "Project", "Main store"],
        ["PR-A", "RAW", "existing", "RRV-101 — Tower Car", "15-11-2026", "Material", "medium", "",
         "RM-00031", "", "120", "Project", "Main store"],
    ], "purchase_requisition_import_template.csv")


@router.post("/import")
async def import_requisitions(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_app_access("p2p")),
):
    ensure_tab_action(user, "p2p", "purchase_requisitions", "create")
    if visibility.allowed_values(user, "p2p:purchase_requisitions", "purpose") is not None:
        # The file has no Purpose column, so every row would skip the restriction.
        raise HTTPException(status_code=422, detail=(
            "Your role limits the Purpose of requisitions, and the import file has no Purpose column — raise them from "
            "the New Requisition form, or ask an admin to widen Purpose for your role."))
    rows = _rekey(read_rows(file.filename, await read_import_upload(file)), IMPORT_COLUMNS)
    check_rows(rows, ["pr_ref", "category_code", "project_type", "project", "item_code", "quantity", "project_inhouse"])
    groups: dict[str, list[tuple[int, dict]]] = {}
    for n, r in enumerate(rows, start=2):
        groups.setdefault((text(r, "pr_ref") or f"(row {n})"), []).append((n, r))

    created, errors = [], []
    for ref, lines in groups.items():
        first_row, head = lines[0]
        try:
            if ref.startswith("(row "):
                raise ValueError("PR Ref is empty — give every row of one requisition the same PR Ref.")
            cat = (text(head, "category_code") or "").upper()
            if cat not in P2P_CATEGORIES:
                raise ValueError(f"Category Code '{cat}' is not valid — use one of {', '.join(P2P_CATEGORIES)}.")
            ptype = (text(head, "project_type") or "").lower()
            if ptype not in P2P_PROJECT_TYPES:
                raise ValueError("Project Type must be 'existing' or 'new'.")
            # Standard / Urgent; an older sheet's High or Critical reads as Urgent, anything else as Standard.
            prio = map_legacy_priority(text(head, "priority"))
            rtype = text(head, "requirement_type")
            if rtype and rtype not in P2P_REQUIREMENT_TYPES:
                raise ValueError(f"Requirement Type must be one of {', '.join(P2P_REQUIREMENT_TYPES)}.")
            items = []
            for n, r in lines:
                qty = parse_number(r, "quantity", f"Row {n} Quantity")
                if not qty or qty <= 0:
                    raise ValueError(f"Row {n}: Quantity must be more than 0.")
                pih = (text(r, "project_inhouse") or "").capitalize()
                if pih not in ("Project", "Inhouse"):
                    raise ValueError(f"Row {n}: Project / Inhouse must be Project or Inhouse.")
                code = text(r, "item_code")
                if not code:
                    raise ValueError(f"Row {n}: Item Code is empty — every line is an Item Master item.")
                master = db.query(StoreItem).filter(func.lower(StoreItem.item_code) == code.strip().lower()).first()
                if master is None:
                    raise ValueError(f"Row {n}: Item Code '{code}' isn't in the Item Master. Add the item in Store › Item Master "
                                     "first, then use its code here.")
                items.append(P2PRequestItemPayload(store_item_id=master.id, make=text(r, "make"), quantity=qty,
                                                   project_inhouse=pih, ship_to=text(r, "ship_to")))
            payload = P2PRequestCreate(
                project_label=text(head, "project"), category_code=cat, project_type=ptype,
                required_date=parse_date(head, "required_date", "Required By"), requirement_type=rtype, priority=prio,
                remarks=text(head, "remarks"), items=items,
            )
            pr = await create_p2p_request(payload, background_tasks, db, user)
            created.append({"ref": ref, "p2p_number": pr.p2p_number})
        except ValueError as e:
            db.rollback()
            errors.append({"ref": ref, "row": first_row, "reason": str(e)})
        except HTTPException as e:
            db.rollback()
            errors.append({"ref": ref, "row": first_row, "reason": str(e.detail)})
    return {"created": created, "errors": errors}


def _rekey(rows: list[dict], columns: list[tuple[str, str]]) -> list[dict]:
    """Template headers are labels ("Price", "Lead Time (days)"); map each
    normalised label (and the bare key) onto the column key the import reads."""
    alias = {}
    for key, label in columns:
        alias[norm_header(label)] = key
        alias[norm_header(key)] = key
    return [{alias.get(k, k): v for k, v in r.items()} for r in rows]


# ── Item lines from Excel on the New / Edit Requisition form (owner, 2026-12-12) ──────────────
# The file only fills the form's item table: nothing is saved until the requester submits the form,
# which checks every line again. Item Code (optional) = an Item Master item, matched by its code only
# (never by name); without it the line is typed by hand like the form's manual lines.

LINE_IMPORT_COLUMNS = [
    ("item_code", "Item Code"), ("category", "Category *"), ("item_name", "Item Name *"),
    ("specification", "Technical Details"), ("make", "Make"), ("part_code", "Part Code"), ("unit", "UOM *"),
    ("quantity", "Quantity *"), ("ship_to", "Ship To"),
]
MAX_IMPORT_LINES = 300


def _line_importer(user: User = Depends(require_app_access("p2p"))) -> User:
    from app.core.permission_registry import can_perform

    if not (can_perform(user, "p2p", "purchase_requisitions", "create") or can_perform(user, "p2p", "purchase_requisitions", "edit")):
        raise HTTPException(status_code=403, detail=(
            "You need 'Create' (or 'Edit') on Procurement › Purchase Requisitions to fill a requisition from Excel. "
            "Ask an admin to add it to your role in Organization › Role & Permissions."))
    return user


@router.get("/lines-import/template")
def line_import_template(_user: User = Depends(_line_importer)):
    from app.modules.erp.importing import xlsx_response

    return xlsx_response("Items", [label for _, label in LINE_IMPORT_COLUMNS], [
        ["", "Hydraulics", "Hydraulic hose", "1/2 inch, 2 wire, 350 bar", "Parker", "", "MTR", 25, "Main plant"],
        ["", "Electrical", "MCB", "32 A, 4 pole, C curve", "Schneider", "", "NOS", 4, ""],
        ["01", "", "", "", "", "", "", 10, ""],
    ], "requisition_items_template.xlsx", widths=[12, 18, 30, 34, 14, 14, 9, 11, 26])


@router.post("/lines-import")
async def import_requisition_lines(file: UploadFile = File(...), db: Session = Depends(get_db),
                                   user: User = Depends(_line_importer)):
    """Read the item rows of an Excel / CSV file and return them as form lines. Every row is checked;
    if any row is wrong nothing is returned and the reply lists each row with what to fix."""
    rows = _rekey(read_rows(file.filename, await read_import_upload(file)), LINE_IMPORT_COLUMNS)
    rows = [r for r in rows if any((text(r, k) or "") for k, _ in LINE_IMPORT_COLUMNS)]  # blank rows skipped
    check_rows(rows, ["quantity"])
    if len(rows) > MAX_IMPORT_LINES:
        raise HTTPException(status_code=422, detail=(
            f"The file has {len(rows)} item rows; one requisition takes at most {MAX_IMPORT_LINES}. "
            "Split the items over more requisitions (or more files)."))
    codes = {(text(r, "item_code") or "").strip().lower() for r in rows} - {""}
    masters = {}
    if codes:
        masters = {(m.item_code or "").strip().lower(): m for m in db.query(StoreItem).filter(
            func.lower(func.trim(StoreItem.item_code)).in_(codes)).all()}

    lines, errors = [], []
    for n, r in enumerate(rows, start=2):
        try:
            qty = parse_number(r, "quantity", f"Row {n} Quantity")
            if not qty or qty <= 0:
                raise ValueError(f"Row {n}: Quantity must be more than 0.")
            ship_to = (text(r, "ship_to") or "").strip()[:255]
            code = (text(r, "item_code") or "").strip()
            if code:
                m = masters.get(code.lower())
                if m is None:
                    raise ValueError(f"Row {n}: Item Code '{code}' isn't in the Item Master — check the code, or leave "
                                     "Item Code empty and fill Category, Item Name and UOM instead.")
                if (m.status or "active") != "active":
                    raise ValueError(f"Row {n}: Item Code '{code}' ({m.item_name}) is {m.status} in the Item Master, so it "
                                     "can't be requested. Ask Store to make it active, or use another item.")
                lines.append({"store_item_id": m.id, "item_code": m.item_code, "item_name": m.item_name,
                              "quantity": qty, "ship_to": ship_to})
                continue
            category = (text(r, "category") or "").strip()
            name = (text(r, "item_name") or "").strip()
            spec = (text(r, "specification") or "").strip()
            unit = (text(r, "unit") or "").strip().upper()
            missing = [label for label, v in (("Category", category), ("Item Name", name), ("UOM", unit)) if not v]
            if missing:
                raise ValueError(f"Row {n}: fill {', '.join(missing)} — or give the Item Code of an Item Master item.")
            if len(category) > 100:
                raise ValueError(f"Row {n}: Category is {len(category)} characters — keep it within 100.")
            if len(unit) > 20:
                raise ValueError(f"Row {n}: UOM '{unit}' is too long — keep it within 20 characters (e.g. NOS, KG, MTR).")
            full = len(name) + (len(spec) + 3 if spec else 0)
            if full > 255:
                raise ValueError(f"Row {n} ({name[:40]}): Item Name and Technical Details together are {full} characters — "
                                 "keep them within 255 and attach a specification file for the rest.")
            lines.append({"store_item_id": None, "category": category, "item_name": name, "specification": spec,
                          "make": (text(r, "make") or "").strip()[:100], "part_code": (text(r, "part_code") or "").strip()[:100],
                          "unit": unit, "quantity": qty, "ship_to": ship_to})
        except ValueError as e:
            errors.append(str(e))
    if errors:
        shown = errors[:25]
        more = f" …and {len(errors) - 25} more row(s)." if len(errors) > 25 else ""
        raise HTTPException(status_code=422, detail=(
            f"{len(errors)} row(s) of the file need fixing — nothing was added to the form: " + " ".join(shown) + more))
    return {"lines": lines}
