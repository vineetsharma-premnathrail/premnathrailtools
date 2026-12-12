"""HR & Administration — designations, grades and shifts masters.

Owner: Agent A. Every endpoint here is HR-management only
(`Depends(require_hr)`). Masters are never hard-deleted while something
still points at them — the DELETE endpoints refuse with a 409 that says what
uses the row and suggests deactivating instead."""
from app.core.like import like_escape
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department
from app.modules.hr.models.masters import HrGrade, HrDesignation, HrShift, HrWorkSite
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.schemas.masters import (
    HrGradeCreate, HrGradeUpdate, HrGradeResponse,
    HrDesignationCreate, HrDesignationUpdate, HrDesignationResponse,
    HrShiftCreate, HrShiftUpdate, HrShiftResponse,
    HrLookupOption, HrLookupUser, HrLookupsResponse, HrLookupPerson, HrQuickAdd,
)
from app.modules.hr.schemas.geo_punch import HrPunchLocationCreate, HrPunchLocationResponse, HrPunchLocationUpdate
from app.core.permissions import ensure_can_delete, require_feature_action
from pydantic import BaseModel
from app.modules.hr.services.access import require_hr_tab
from app.modules.hr.services.access import require_hr as require_hr_app

router = APIRouter(prefix="/hr/masters", tags=["HR"])

# HR-team gate for this file: hr app + Permission Matrix › HR › masters.
require_hr = require_hr_tab("masters")
require_hr_create = require_hr_tab("masters", "create")
require_hr_edit = require_hr_tab("masters", "edit")
# Adding a site / department from the Add Employee form: whoever may add employees.
require_employee_create = require_hr_tab("employees", "create")
# The employee edit form also reads the designation list (department filter).
require_hr_designations_read = require_hr_tab(("masters", "employees"))


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _count_by(db: Session, column) -> dict[int, int]:
    rows = db.query(column, func.count()).filter(column.isnot(None)).group_by(column).all()
    return {k: v for k, v in rows}


# =================================================================== Lookups

@router.get("/lookups", response_model=HrLookupsResponse)
async def get_lookups(
    include_inactive: bool = Query(False, description="Also return inactive masters and deactivated users"),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_app),  # shared by every HR tab's forms
):
    """Dropdown data for every HR form: departments, plants, designations,
    grades, shifts and people (for manager / handover pickers)."""
    depts = db.query(Department).order_by(Department.name).all()
    branches = db.query(Branch).order_by(Branch.name).all()
    desig_q = db.query(HrDesignation)
    grade_q = db.query(HrGrade)
    shift_q = db.query(HrShift)
    user_q = db.query(User)
    if not include_inactive:
        desig_q = desig_q.filter(HrDesignation.is_active.is_(True))
        grade_q = grade_q.filter(HrGrade.is_active.is_(True))
        shift_q = shift_q.filter(HrShift.is_active.is_(True))
        user_q = user_q.filter(User.is_active.is_(True))
    # Employee code beside each person, so a manager is picked by name and code.
    codes = dict(db.query(HrEmployeeProfile.user_id, HrEmployeeProfile.employee_code)
                 .filter(HrEmployeeProfile.user_id.isnot(None), HrEmployeeProfile.employee_code.isnot(None)).all())
    return HrLookupsResponse(
        departments=[HrLookupOption(id=d.id, name=d.name, code=d.code, branch_id=d.branch_id) for d in depts],
        branches=[HrLookupOption(id=b.id, name=b.name, code=b.code, is_active=(b.status or "active") == "active") for b in branches],
        designations=[HrLookupOption(id=d.id, name=d.name, code=d.code, is_active=d.is_active) for d in desig_q.order_by(HrDesignation.name).all()],
        grades=[HrLookupOption(id=g.id, name=g.name, code=g.code, is_active=g.is_active) for g in grade_q.order_by(HrGrade.level, HrGrade.code).all()],
        shifts=[HrLookupOption(id=s.id, name=s.name, code=s.code, is_active=s.is_active,
                               time_range=f"{s.start_time:%H:%M}–{s.end_time:%H:%M}") for s in shift_q.order_by(HrShift.start_time).all()],
        users=[
            HrLookupUser(id=u.id, name=u.name, email=u.email, employee_code=codes.get(u.id), designation=u.designation,
                         department=u.department, is_active=u.is_active)
            for u in user_q.order_by(User.name).all()
        ],
        work_sites=[HrLookupOption(id=w.id, name=w.name, branch_id=w.branch_id, is_active=w.is_active)
                    for w in db.query(HrWorkSite).order_by(HrWorkSite.name).all()],
        people=_people(db, include_inactive),
        biometric_devices=_machines(db),
    )


def _machines(db: Session) -> list[HrLookupOption]:
    """Machines HR approved (HR › Masters › Biometric Machines), oldest first: each gets an
    Attendance ID box on the employee form. A machine waiting for approval is not offered."""
    from app.modules.hr.models.biometric import HrBiometricDevice as D

    rows = db.query(D).filter(D.approved_at.isnot(None)).order_by(D.first_seen_at.asc().nullslast(), D.id.asc()).all()
    return [HrLookupOption(id=d.id, name=d.name or d.serial_no, code=d.serial_no, is_active=d.is_active) for d in rows]


def _people(db: Session, include_inactive: bool) -> list[HrLookupPerson]:
    """HR's own employee records (with or without a portal login), for the supervisor picker."""
    P = HrEmployeeProfile
    q = db.query(P, User.name, User.is_active).outerjoin(User, User.id == P.user_id)
    if not include_inactive:
        q = q.filter(P.employment_status != "exited")
    out = []
    for p, uname, uactive in q.all():
        name = uname or p.full_name
        if not name:
            continue
        active = p.employment_status != "exited" and (uactive is not False)
        out.append(HrLookupPerson(profile_id=p.id, user_id=p.user_id, employee_code=p.employee_code, name=name, is_active=active))
    # Directors (Partners, set in Company Info) can be a reporting manager without an HR record or code.
    with_record = {o.user_id for o in out if o.user_id}
    for u in db.query(User).filter(User.is_partner.is_(True), User.is_active.is_(True)).all():
        if u.id not in with_record and u.name:
            out.append(HrLookupPerson(user_id=u.id, name=u.name, is_active=True, is_director=True))
        elif u.id in with_record:
            for o in out:
                if o.user_id == u.id:
                    o.is_director = True
    return sorted(out, key=lambda x: x.name.lower())


# =================================================================== Quick add from the employee form

@router.post("/work-sites", response_model=HrLookupOption, status_code=201)
async def add_work_site(payload: HrQuickAdd, db: Session = Depends(get_db), user: User = Depends(require_employee_create)):
    """Add a site by name (Add Employee form, "+ Add site" in the Plant / Site dropdown). The
    same name again returns the site that already exists. A plant name can't be reused as a site."""
    plant = db.get(Branch, payload.branch_id) if payload.branch_id else None
    if payload.branch_id and plant is None:
        raise HTTPException(status_code=422, detail=f"Plant #{payload.branch_id} does not exist. Pick the plant from the list.")
    if db.query(Branch).filter(func.lower(Branch.name) == payload.name.lower()).first():
        raise HTTPException(status_code=409, detail=f"'{payload.name}' is already a plant - pick it from the Plant / Site list instead of adding it as a site.")
    q = db.query(HrWorkSite).filter(func.lower(HrWorkSite.name) == payload.name.lower())
    q = q.filter(HrWorkSite.branch_id == plant.id) if plant else q.filter(HrWorkSite.branch_id.is_(None))
    hit = q.first()
    if hit is None:
        hit = HrWorkSite(branch_id=plant.id if plant else None, name=payload.name, created_by_id=user.id)
        db.add(hit)
        db.commit()
        db.refresh(hit)
    return HrLookupOption(id=hit.id, name=hit.name, branch_id=hit.branch_id, is_active=hit.is_active)


# =================================================================== Punch locations
# A site with a map position + radius: phone check-ins within the radius count
# at once; farther ones need the reporting manager (services/geo_punch.py).

def _location_out(s: HrWorkSite, branches: dict[int, str], counts: dict[int, int]) -> HrPunchLocationResponse:
    from app.modules.hr.services.geo_punch import map_url

    return HrPunchLocationResponse(
        id=s.id, name=s.name, branch_id=s.branch_id, branch_name=branches.get(s.branch_id or 0),
        latitude=float(s.latitude) if s.latitude is not None else None,
        longitude=float(s.longitude) if s.longitude is not None else None,
        radius_m=s.radius_m or 200, is_active=s.is_active, map_url=map_url(s.latitude, s.longitude),
        employees=counts.get(s.id, 0),
    )


def _location_plant(db: Session, branch_id: int | None) -> None:
    if branch_id and db.get(Branch, branch_id) is None:
        raise HTTPException(status_code=422, detail=f"Plant #{branch_id} does not exist. Pick the plant from the list, or leave it blank.")


@router.get("/punch-locations", response_model=list[HrPunchLocationResponse])
async def list_punch_locations(db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    """Every site (with or without a map position), sorted by name."""
    branches = {b.id: b.name for b in db.query(Branch.id, Branch.name).all()}
    counts = _count_by(db, HrEmployeeProfile.work_site_id)
    return [_location_out(s, branches, counts) for s in db.query(HrWorkSite).order_by(HrWorkSite.name, HrWorkSite.id).all()]


@router.post("/punch-locations", response_model=HrPunchLocationResponse, status_code=201)
async def create_punch_location(payload: HrPunchLocationCreate, db: Session = Depends(get_db), user: User = Depends(require_hr_create)):
    _location_plant(db, payload.branch_id)
    if db.query(Branch).filter(func.lower(Branch.name) == payload.name.lower()).first() is not None and payload.branch_id is None:
        raise HTTPException(status_code=409, detail=f"'{payload.name}' is a plant name. Pick that plant in 'Plant' and give the location its own name, e.g. '{payload.name} - main gate'.")
    q = db.query(HrWorkSite).filter(func.lower(HrWorkSite.name) == payload.name.lower())
    q = q.filter(HrWorkSite.branch_id == payload.branch_id) if payload.branch_id else q.filter(HrWorkSite.branch_id.is_(None))
    if q.first() is not None:
        raise HTTPException(status_code=409, detail=f"A site called '{payload.name}' already exists under this plant. Edit that one to set its map position instead.")
    s = HrWorkSite(name=payload.name, branch_id=payload.branch_id, latitude=Decimal(str(payload.latitude)),
                   longitude=Decimal(str(payload.longitude)), radius_m=payload.radius_m, created_by_id=user.id)
    db.add(s)
    db.commit()
    db.refresh(s)
    return _location_out(s, {b.id: b.name for b in db.query(Branch.id, Branch.name).all()}, {})


@router.patch("/punch-locations/{site_id}", response_model=HrPunchLocationResponse)
async def update_punch_location(site_id: int, payload: HrPunchLocationUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_edit)):
    s = db.get(HrWorkSite, site_id)
    if s is None:
        raise HTTPException(status_code=404, detail=f"Site #{site_id} does not exist. It may have been removed — refresh the list.")
    data = payload.model_dump(exclude_unset=True)
    if "branch_id" in data:
        _location_plant(db, data["branch_id"])
    lat = data.get("latitude", float(s.latitude) if s.latitude is not None else None)
    lng = data.get("longitude", float(s.longitude) if s.longitude is not None else None)
    if (lat is None) != (lng is None):
        raise HTTPException(status_code=422, detail="Enter both latitude and longitude (or clear both). Copy them from Google Maps: long-press the spot, then copy the two numbers shown.")
    if data.get("name"):
        s.name = data["name"]
    if "branch_id" in data:
        s.branch_id = data["branch_id"]
    if "latitude" in data or "longitude" in data:
        s.latitude = Decimal(str(lat)) if lat is not None else None
        s.longitude = Decimal(str(lng)) if lng is not None else None
    if data.get("radius_m") is not None:
        s.radius_m = data["radius_m"]
    if data.get("is_active") is not None:
        s.is_active = data["is_active"]
    db.commit()
    db.refresh(s)
    return _location_out(s, {b.id: b.name for b in db.query(Branch.id, Branch.name).all()}, _count_by(db, HrEmployeeProfile.work_site_id))


@router.delete("/punch-locations/{site_id}")
async def delete_punch_location(site_id: int, db: Session = Depends(get_db), user: User = Depends(require_hr)):
    """Delete a site that was never used (added by mistake). One that employees work at or that a
    punch was recorded at is kept — deactivate it instead, so history stays intact."""
    from app.core.audit import record_audit
    from app.modules.hr.models.punch import HrPunch

    s = db.get(HrWorkSite, site_id)
    if s is None:
        raise HTTPException(status_code=404, detail=f"Site #{site_id} does not exist. It may already have been deleted — refresh the list.")
    ensure_can_delete(user, s, "hr", "masters", what="punch location")
    uses = []
    n = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.work_site_id == site_id).count()
    if n:
        uses.append(_plural(n, "employee record"))
    n = db.query(HrPunch).filter(HrPunch.location_id == site_id).count()
    if n:
        uses.append(f"{n} punch{'' if n == 1 else 'es'}")
    if uses:
        raise HTTPException(status_code=409, detail=(
            f"Site '{s.name}' can't be deleted because it is used by {', '.join(uses)}. Deactivate it instead so it can't be "
            "picked any more, while history stays intact."))
    record_audit(db, entity_type="hr_work_site", entity_id=s.id, action="delete", module_key="hr",
                 summary=f"Punch location '{s.name}' deleted (never used)", user_id=user.id)
    db.delete(s)
    db.commit()
    return {"ok": True}


@router.post("/departments", response_model=HrLookupOption, status_code=201)
async def add_department(payload: HrQuickAdd, db: Session = Depends(get_db), _user: User = Depends(require_employee_create)):
    """Add a department by name (Add Employee form, "+ Add department" in the Department dropdown),
    under the chosen plant — or serving every plant when a site was picked instead. Heads and the
    rest are set later in Organization > Departments. The same name again returns the existing one."""
    from app.modules.organization.services.provisioning import unique_code

    plant = db.get(Branch, payload.branch_id) if payload.branch_id else None
    if payload.branch_id and plant is None:
        raise HTTPException(status_code=422, detail=f"Plant #{payload.branch_id} does not exist. Pick the plant from the list.")
    q = db.query(Department).filter(func.lower(Department.name) == payload.name.lower())
    q = q.filter(Department.branch_id == plant.id) if plant else q.filter(Department.branch_id.is_(None))
    hit = q.first()
    if hit is None:
        hit = Department(branch_id=plant.id if plant else None, name=payload.name, code=unique_code(db, Department, payload.name))
        db.add(hit)
        db.commit()
        db.refresh(hit)
    return HrLookupOption(id=hit.id, name=hit.name, code=hit.code, branch_id=hit.branch_id)



@router.post("/designations/quick", response_model=HrLookupOption, status_code=201)
async def quick_add_designation(payload: HrQuickAdd, db: Session = Depends(get_db), _user: User = Depends(require_employee_create)):
    """Add a designation by name from the Add Employee form (owner, 2026-12-12): a name picked from the
    standard list or typed with "+ Add designation". The same name again returns the existing one (a
    deactivated one is switched back on). Grade, department and the rest are set later in HR > Masters."""
    import re

    hit = db.query(HrDesignation).filter(func.lower(HrDesignation.name) == payload.name.lower()).first()
    if hit is None:
        # Code (max 30, unique): the name in capitals without spaces / symbols, then -2, -3 … if taken.
        base = re.sub(r"[^A-Z0-9]+", "-", payload.name.upper()).strip("-")[:24] or "DESIG"
        code, n = base, 2
        while db.query(HrDesignation.id).filter(func.upper(HrDesignation.code) == code).first():
            code, n = f"{base}-{n}", n + 1
        hit = HrDesignation(name=payload.name, code=code, is_active=True)
        db.add(hit)
        db.commit()
        db.refresh(hit)
    elif not hit.is_active:
        hit.is_active = True
        db.commit()
    return HrLookupOption(id=hit.id, name=hit.name, code=hit.code, is_active=hit.is_active)

# =================================================================== Grades

def _grade_response(g: HrGrade, counts: dict[int, int] | None = None) -> HrGradeResponse:
    return HrGradeResponse.model_validate(g).model_copy(update={"employee_count": (counts or {}).get(g.id, 0)})


def _ensure_grade_unique(db: Session, code: str | None, exclude_id: int | None = None) -> None:
    if not code:
        return
    q = db.query(HrGrade).filter(func.upper(HrGrade.code) == code.upper())
    if exclude_id:
        q = q.filter(HrGrade.id != exclude_id)
    clash = q.first()
    if clash:
        raise HTTPException(
            status_code=409,
            detail=f"Grade code '{code}' is already used by grade '{clash.name}'. Pick a different code, or edit that grade instead.",
        )


@router.get("/grades", response_model=list[HrGradeResponse])
async def list_grades(
    include_inactive: bool = Query(True),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr),
):
    q = db.query(HrGrade)
    if not include_inactive:
        q = q.filter(HrGrade.is_active.is_(True))
    if search and search.strip():
        like = f"%{like_escape(search.strip())}%"
        q = q.filter(or_(HrGrade.code.ilike(like, escape="\\"), HrGrade.name.ilike(like, escape="\\")))
    counts = _count_by(db, HrEmployeeProfile.grade_id)
    return [_grade_response(g, counts) for g in q.order_by(HrGrade.level, HrGrade.code).all()]


@router.post("/grades", response_model=HrGradeResponse, status_code=201)
async def create_grade(payload: HrGradeCreate, db: Session = Depends(get_db), _user: User = Depends(require_hr_create)):
    _ensure_grade_unique(db, payload.code)
    grade = HrGrade(**payload.model_dump())
    db.add(grade)
    db.commit()
    db.refresh(grade)
    return _grade_response(grade)


@router.patch("/grades/{grade_id}", response_model=HrGradeResponse)
async def update_grade(grade_id: int, payload: HrGradeUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_edit)):
    grade = db.get(HrGrade, grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail=f"Grade #{grade_id} does not exist. It may have been deleted — refresh the list.")
    data = payload.model_dump(exclude_unset=True)
    for key in ("code", "name", "level", "is_active"):
        if key in data and data[key] is None:
            raise HTTPException(status_code=422, detail=f"Grade {key.replace('_', ' ')} cannot be cleared. Enter a value or leave the field unchanged.")
    _ensure_grade_unique(db, data.get("code"), exclude_id=grade.id)
    for k, v in data.items():
        setattr(grade, k, v)
    db.commit()
    db.refresh(grade)
    return _grade_response(grade, _count_by(db, HrEmployeeProfile.grade_id))


@router.delete("/grades/{grade_id}")
async def delete_grade(grade_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    grade = db.get(HrGrade, grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail=f"Grade #{grade_id} does not exist. It may already have been deleted — refresh the list.")
    ensure_can_delete(_user, grade, "hr", "masters", what="grade")  # no creator column: 'delete' decides
    uses = []
    n = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.grade_id == grade_id).count()
    if n:
        uses.append(_plural(n, "employee profile"))
    n = db.query(HrDesignation).filter(HrDesignation.grade_id == grade_id).count()
    if n:
        uses.append(_plural(n, "designation"))
    n = db.query(HrLifecycleEvent).filter(or_(HrLifecycleEvent.from_grade_id == grade_id, HrLifecycleEvent.to_grade_id == grade_id)).count()
    if n:
        uses.append(_plural(n, "lifecycle event"))
    if uses:
        raise HTTPException(
            status_code=409,
            detail=f"Grade '{grade.code}' can't be deleted because it is used by {', '.join(uses)}. Deactivate it instead so it can't be picked for anyone new, while history stays intact.",
        )
    db.delete(grade)
    db.commit()
    return {"ok": True}


# =================================================================== Designations

def _designation_response(db: Session, d: HrDesignation, counts: dict[int, int] | None = None,
                          depts: dict[int, str] | None = None, grades: dict[int, HrGrade] | None = None) -> HrDesignationResponse:
    dept_name = None
    grade = None
    if d.department_id:
        if depts is not None:
            dept_name = depts.get(d.department_id)
        else:
            dept = db.get(Department, d.department_id)
            dept_name = dept.name if dept else None
    if d.grade_id:
        grade = grades.get(d.grade_id) if grades is not None else db.get(HrGrade, d.grade_id)
    return HrDesignationResponse.model_validate(d).model_copy(update={
        "department_name": dept_name,
        "grade_name": grade.name if grade else None,
        "grade_code": grade.code if grade else None,
        "employee_count": (counts or {}).get(d.id, 0),
    })


def _validate_designation_refs(db: Session, department_id: int | None, grade_id: int | None) -> None:
    if department_id and not db.get(Department, department_id):
        raise HTTPException(status_code=422, detail=f"Department #{department_id} does not exist. Pick a department from the list, or leave it blank if the designation applies to every department.")
    if grade_id:
        g = db.get(HrGrade, grade_id)
        if not g:
            raise HTTPException(status_code=422, detail=f"Grade #{grade_id} does not exist. Pick a grade from the list or leave it blank.")
        if not g.is_active:
            raise HTTPException(status_code=422, detail=f"Grade '{g.code}' is deactivated. Pick an active grade, or reactivate '{g.code}' under Masters > Grades first.")


def _ensure_designation_unique(db: Session, name: str | None, code: str | None, exclude_id: int | None = None) -> None:
    if name:
        q = db.query(HrDesignation).filter(func.lower(HrDesignation.name) == name.lower())
        if exclude_id:
            q = q.filter(HrDesignation.id != exclude_id)
        clash = q.first()
        if clash:
            raise HTTPException(status_code=409, detail=f"A designation named '{clash.name}' already exists (code {clash.code}). Use that one, or give this designation a different name.")
    if code:
        q = db.query(HrDesignation).filter(func.upper(HrDesignation.code) == code.upper())
        if exclude_id:
            q = q.filter(HrDesignation.id != exclude_id)
        clash = q.first()
        if clash:
            raise HTTPException(status_code=409, detail=f"Designation code '{code}' is already used by '{clash.name}'. Pick a different code.")


@router.get("/designations", response_model=list[HrDesignationResponse])
async def list_designations(
    include_inactive: bool = Query(True),
    department_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr_designations_read),
):
    q = db.query(HrDesignation)
    if not include_inactive:
        q = q.filter(HrDesignation.is_active.is_(True))
    if department_id:
        q = q.filter(HrDesignation.department_id == department_id)
    if search and search.strip():
        like = f"%{like_escape(search.strip())}%"
        q = q.filter(or_(HrDesignation.name.ilike(like, escape="\\"), HrDesignation.code.ilike(like, escape="\\")))
    counts = _count_by(db, HrEmployeeProfile.designation_id)
    depts = {d.id: d.name for d in db.query(Department).all()}
    grades = {g.id: g for g in db.query(HrGrade).all()}
    return [_designation_response(db, d, counts, depts, grades) for d in q.order_by(HrDesignation.name).all()]


@router.post("/designations", response_model=HrDesignationResponse, status_code=201)
async def create_designation(payload: HrDesignationCreate, db: Session = Depends(get_db), _user: User = Depends(require_hr_create)):
    _ensure_designation_unique(db, payload.name, payload.code)
    _validate_designation_refs(db, payload.department_id, payload.grade_id)
    d = HrDesignation(**payload.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    return _designation_response(db, d)


@router.patch("/designations/{designation_id}", response_model=HrDesignationResponse)
async def update_designation(designation_id: int, payload: HrDesignationUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_edit)):
    d = db.get(HrDesignation, designation_id)
    if not d:
        raise HTTPException(status_code=404, detail=f"Designation #{designation_id} does not exist. It may have been deleted — refresh the list.")
    data = payload.model_dump(exclude_unset=True)
    for key in ("code", "name", "is_active"):
        if key in data and data[key] is None:
            raise HTTPException(status_code=422, detail=f"Designation {key.replace('_', ' ')} cannot be cleared. Enter a value or leave the field unchanged.")
    _ensure_designation_unique(db, data.get("name"), data.get("code"), exclude_id=d.id)
    new_grade = data.get("grade_id") if "grade_id" in data and data.get("grade_id") != d.grade_id else None
    _validate_designation_refs(db, data.get("department_id"), new_grade)
    renamed = "name" in data and data["name"] != d.name
    for k, v in data.items():
        setattr(d, k, v)
    if renamed:
        # Keep the mirrored free-text User.designation in step for everyone
        # who holds this designation (see services/employee_sync).
        user_ids = [uid for (uid,) in db.query(HrEmployeeProfile.user_id).filter(HrEmployeeProfile.designation_id == d.id).all() if uid]
        for u in db.query(User).filter(User.id.in_(user_ids)).all() if user_ids else []:
            u.designation = d.name
    db.commit()
    db.refresh(d)
    return _designation_response(db, d, _count_by(db, HrEmployeeProfile.designation_id))


@router.delete("/designations/{designation_id}")
async def delete_designation(designation_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    d = db.get(HrDesignation, designation_id)
    if not d:
        raise HTTPException(status_code=404, detail=f"Designation #{designation_id} does not exist. It may already have been deleted — refresh the list.")
    ensure_can_delete(_user, d, "hr", "masters", what="designation")
    uses = []
    n = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.designation_id == designation_id).count()
    if n:
        uses.append(_plural(n, "employee profile"))
    n = db.query(HrLifecycleEvent).filter(or_(HrLifecycleEvent.from_designation_id == designation_id, HrLifecycleEvent.to_designation_id == designation_id)).count()
    if n:
        uses.append(_plural(n, "lifecycle event"))
    if uses:
        raise HTTPException(
            status_code=409,
            detail=f"Designation '{d.name}' can't be deleted because it is used by {', '.join(uses)}. Deactivate it instead — current holders keep it, but it can't be picked for anyone new.",
        )
    db.delete(d)
    db.commit()
    return {"ok": True}


# =================================================================== Shifts

def _shift_hours(start, end) -> Decimal:
    s = start.hour * 60 + start.minute
    e = end.hour * 60 + end.minute
    minutes = e - s if e > s else (24 * 60 - s) + e
    return (Decimal(minutes) / Decimal(60)).quantize(Decimal("0.01"))


def _shift_response(s: HrShift, counts: dict[int, int] | None = None, branches: dict[int, str] | None = None, db: Session | None = None) -> HrShiftResponse:
    branch_name = None
    if s.branch_id:
        if branches is not None:
            branch_name = branches.get(s.branch_id)
        elif db is not None:
            b = db.get(Branch, s.branch_id)
            branch_name = b.name if b else None
    return HrShiftResponse.model_validate(s).model_copy(update={"branch_name": branch_name, "employee_count": (counts or {}).get(s.id, 0)})


def _ensure_shift_unique(db: Session, code: str | None, exclude_id: int | None = None) -> None:
    if not code:
        return
    q = db.query(HrShift).filter(func.upper(HrShift.code) == code.upper())
    if exclude_id:
        q = q.filter(HrShift.id != exclude_id)
    clash = q.first()
    if clash:
        raise HTTPException(status_code=409, detail=f"Shift code '{code}' is already used by shift '{clash.name}'. Pick a different code.")


def _validate_shift(db: Session, start, end, branch_id: int | None, branch_changed: bool) -> None:
    if start == end:
        raise HTTPException(status_code=422, detail="Shift start and end time are the same. Enter the time the shift ends (for a night shift, an end time earlier than the start is fine — it means the next morning).")
    if branch_id and branch_changed and not db.get(Branch, branch_id):
        raise HTTPException(status_code=422, detail=f"Plant #{branch_id} does not exist. Pick a plant from the list, or leave it blank if the shift applies at every plant.")


@router.get("/shifts", response_model=list[HrShiftResponse])
async def list_shifts(
    include_inactive: bool = Query(True),
    branch_id: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_hr),
):
    q = db.query(HrShift)
    if not include_inactive:
        q = q.filter(HrShift.is_active.is_(True))
    if branch_id:
        q = q.filter(or_(HrShift.branch_id == branch_id, HrShift.branch_id.is_(None)))
    if search and search.strip():
        like = f"%{like_escape(search.strip())}%"
        q = q.filter(or_(HrShift.code.ilike(like, escape="\\"), HrShift.name.ilike(like, escape="\\")))
    counts = _count_by(db, HrEmployeeProfile.shift_id)
    branches = {b.id: b.name for b in db.query(Branch).all()}
    return [_shift_response(s, counts, branches) for s in q.order_by(HrShift.start_time, HrShift.code).all()]


@router.post("/shifts", response_model=HrShiftResponse, status_code=201)
async def create_shift(payload: HrShiftCreate, db: Session = Depends(get_db), _user: User = Depends(require_hr_create)):
    _ensure_shift_unique(db, payload.code)
    _validate_shift(db, payload.start_time, payload.end_time, payload.branch_id, True)
    data = payload.model_dump()
    if data.get("working_hours") is None:
        data["working_hours"] = _shift_hours(payload.start_time, payload.end_time)
    if data.get("is_night") is None:
        data["is_night"] = payload.end_time < payload.start_time
    s = HrShift(**data)
    db.add(s)
    db.commit()
    db.refresh(s)
    return _shift_response(s, db=db)


@router.patch("/shifts/{shift_id}", response_model=HrShiftResponse)
async def update_shift(shift_id: int, payload: HrShiftUpdate, db: Session = Depends(get_db), _user: User = Depends(require_hr_edit)):
    s = db.get(HrShift, shift_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Shift #{shift_id} does not exist. It may have been deleted — refresh the list.")
    data = payload.model_dump(exclude_unset=True)
    for key in ("code", "name", "start_time", "end_time", "grace_minutes", "is_active", "is_night"):
        if key in data and data[key] is None:
            raise HTTPException(status_code=422, detail=f"Shift {key.replace('_', ' ')} cannot be cleared. Enter a value or leave the field unchanged.")
    _ensure_shift_unique(db, data.get("code"), exclude_id=s.id)
    start = data.get("start_time", s.start_time)
    end = data.get("end_time", s.end_time)
    _validate_shift(db, start, end, data.get("branch_id"), "branch_id" in data and data.get("branch_id") != s.branch_id)
    times_changed = "start_time" in data or "end_time" in data
    for k, v in data.items():
        setattr(s, k, v)
    if times_changed and "working_hours" not in data:
        s.working_hours = _shift_hours(start, end)
    if times_changed and "is_night" not in data:
        s.is_night = end < start
    if data.get("is_active") is False and s.is_default:
        s.is_default = False  # an inactive shift can't stay the default
    db.commit()
    db.refresh(s)
    return _shift_response(s, _count_by(db, HrEmployeeProfile.shift_id), db=db)


class ShiftDefaultIn(BaseModel):
    is_default: bool = True


@router.post("/shifts/{shift_id}/default", response_model=HrShiftResponse)
async def set_default_shift(shift_id: int, payload: ShiftDefaultIn | None = None, db: Session = Depends(get_db),
                            user: User = Depends(require_feature_action("hr", "masters", "shift_default", "edit"))):
    """Make this shift the company default (the one meant for an employee whose record has no shift),
    or clear it (is_default false). Only one shift is the default at a time."""
    from app.core.audit import record_audit

    want = True if payload is None else payload.is_default
    s = db.get(HrShift, shift_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Shift #{shift_id} does not exist. It may have been deleted — refresh the list.")
    if want and not s.is_active:
        raise HTTPException(status_code=409, detail=f"Shift '{s.code}' is inactive, so it can't be the default. Activate it first.")
    if want:
        previous = [o.code for o in db.query(HrShift).filter(HrShift.is_default.is_(True), HrShift.id != s.id).all()]
        db.query(HrShift).filter(HrShift.id != s.id).update({"is_default": False}, synchronize_session=False)
        s.is_default = True
        summary = f"Shift {s.code} set as the default shift" + (f" (was {', '.join(previous)})" if previous else "")
    else:
        s.is_default = False
        summary = f"Shift {s.code} is no longer the default shift"
    record_audit(db, entity_type="hr_shift", entity_id=s.id, action="update", module_key="hr", summary=summary, user_id=user.id)
    db.commit()
    db.refresh(s)
    return _shift_response(s, _count_by(db, HrEmployeeProfile.shift_id), db=db)


@router.delete("/shifts/{shift_id}")
async def delete_shift(shift_id: int, db: Session = Depends(get_db), _user: User = Depends(require_hr)):
    s = db.get(HrShift, shift_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Shift #{shift_id} does not exist. It may already have been deleted — refresh the list.")
    ensure_can_delete(_user, s, "hr", "masters", what="shift")
    uses = []
    n = db.query(HrEmployeeProfile).filter(HrEmployeeProfile.shift_id == shift_id).count()
    if n:
        uses.append(_plural(n, "employee profile"))
    n = db.query(HrAttendance).filter(HrAttendance.shift_id == shift_id).count()
    if n:
        uses.append(_plural(n, "attendance record"))
    if uses:
        raise HTTPException(
            status_code=409,
            detail=f"Shift '{s.code}' can't be deleted because it is used by {', '.join(uses)}. Deactivate it instead so it can't be assigned to anyone new; past attendance keeps pointing at it.",
        )
    db.delete(s)
    db.commit()
    return {"ok": True}
