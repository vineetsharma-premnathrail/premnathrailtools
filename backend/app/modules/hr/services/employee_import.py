"""Bulk add of HR employee records (no portal login) from an Excel file.

Columns = the fields still asked on the Add Employee form (services/workforce_rules.FIELDS minus the
fields that are never shown, the document uploads and the exit fields). Names and codes in the file are
turned into ids here (plant, department within the plant, grade, shift, reporting manager); every row is
then saved through the SAME service the single Add Employee form uses (services/employees.upsert_worker),
inside its own SAVEPOINT, so the required-field rules per worker category, the age check, PAN / Aadhaar
format, the department-plant match, duplicate codes and the audit log all apply.

Preview runs the same path and rolls every savepoint back (nothing saved). Commit keeps the rows that
pass and skips the rest, reporting each with its row number, column and the reason + how to fix it.
No emails or notifications are sent for imported records."""
from __future__ import annotations

import io
import re
from datetime import date, datetime
from itertools import islice
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.import_limits import check_import_bytes, row_limit, too_many_rows_message
from app.modules.hr.models.employee_profile import (
    ATTENDANCE_POLICIES, CLEARANCE_STATUSES, EMPLOYMENT_STATUSES, PROBATION_STATUSES,
    HrEmployeeProfile,
)
from app.modules.hr.models.masters import HrDesignation, HrGrade, HrShift
from app.modules.hr.schemas.employee_profile import BLOOD_GROUPS, GENDERS, MARITAL_STATUSES, HrWorkerCreate
from app.modules.hr.services import employees as svc
from app.modules.hr.services import workforce_rules as rules
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department

# Categories a new record may take (Contract labour retired 2026-12-04).
WORKER_TYPES = rules.FORM_WORKER_TYPES

# Every row runs the full save path (several queries), so one file is kept to a size HR can review.
MAX_ROWS = 1000
DATE_FORMAT_HINT = "DD-MM-YYYY (e.g. 05-01-2026)"

# Statuses an import may set. 'Exited' needs the exit fields, which are recorded on the record itself.
IMPORT_STATUSES = tuple(s for s in EMPLOYMENT_STATUSES if s != "exited")
STATUS_LABELS = {"onboarding": "Onboarding", "active": "Active", "notice": "On notice", "exited": "Exited"}
GENDER_LABELS = {g: g.capitalize() for g in GENDERS}
MARITAL_LABELS = {m: m.capitalize() for m in MARITAL_STATUSES}

_SKIP_SECTIONS = ("documents", "exit")
# Form fields the Excel file does not carry (owner, 2026-12-07): HR sets them on the record after import.
# A new row gets the form defaults (probation Not applicable, induction / medical Pending), and the
# Shift requirement for shop-floor staff is not checked on import.
NOT_IMPORTED = frozenset({
    "probation_status", "probation_end_date", "contract_start_date", "contract_end_date", "shift_id",
    "safety_induction_status", "safety_induction_date", "medical_clearance_status", "medical_fitness_date", "notes",
})
_DATE_KEYS = {
    "date_of_joining", "probation_end_date", "confirmation_date", "contract_start_date", "contract_end_date",
    "date_of_birth", "safety_induction_date", "medical_fitness_date",
}
# Columns whose numbers must stay text (leading zeros, long digits).
TEXT_KEYS = {
    "employee_code", "personal_phone", "emergency_contact_phone", "aadhaar_number", "aadhaar_last4",
    "uan_number", "esic_number", "pan_number", "biometric_code",
}
# Plain-words hint per column, shown in the Instructions sheet.
COLUMN_HINTS = {
    "employee_code": "Required - each person's own Employee ID (no automatic number). It is also the User ID on the biometric machine.",
    "worker_type": "One of the worker categories listed below.",
    "employment_type": "Blank = Permanent.",
    "employment_status": "Blank = Active. Exits are recorded on the employee record after import.",
    "probation_status": "Blank = Not applicable.",
    "branch_id": "Plant name or plant code.",
    "department_id": "Department name — must belong to the plant in the same row (or serve every plant).",
    "designation_id": "Designation name or code, as in HR › Masters › Designations.",
    "grade_id": "Grade code or name.",
    "shift_id": "Shift code or name.",
    "reporting_manager_id": "The manager's employee code or work email. The manager must have a portal login.",
    "weekly_off": "Day names separated by commas, e.g. Sun or Sat, Sun. Blank = Sunday.",
    "attendance_policy": "Blank = the category's usual policy.",
    "ot_eligible": "Yes or No. Blank = the category's usual setting.",
    "pf_applicable": "Yes = PF is deducted; No = exempted / not covered. Blank = not decided yet.",
    "esic_applicable": "Yes = ESI covers the person; No = exempted / above the wage limit. Blank = not decided yet.",
    "work_email": "Company email if the person has one (contact only, no login). Blank = none.",
    "date_of_exit": "Last working day. Blank on an Exited row = the import date.",
    "aadhaar_number": "The full 12-digit Aadhaar number (spaces allowed).",
    "pan_number": "10 characters: 5 letters, 4 digits, 1 letter (e.g. ABCDE1234F).",
    "safety_induction_status": "Blank = Pending for shop-floor categories.",
    "medical_clearance_status": "Blank = Pending for shop-floor categories.",
}


# ------------------------------------------------------------------ columns

def import_fields() -> list[dict]:
    """The form fields the file carries, in form order."""
    return [f for f in rules.FIELDS if f["visible"] != rules.NEVER and not f.get("form_only")
            and f["section"] not in _SKIP_SECTIONS and f["key"] not in NOT_IMPORTED]


def always_required(field: dict) -> bool:
    """Required for every record without a login, whatever the category."""
    req = field["required"]
    if req is None:
        return True
    return bool(req) and all(rules.matches(req, {"has_login": False, "worker_type": wt}) for wt in WORKER_TYPES)


def only_for_categories(field: dict) -> list[str] | None:
    """Worker categories a column applies to, when that depends on the category alone and is not every
    category (e.g. Induction, not for Office staff); None = the column applies to every row."""
    cond = field.get("visible")
    if not cond or any(set(clause) != {"worker_type"} for clause in cond):
        return None
    allowed = [wt for wt in WORKER_TYPES if rules.matches(cond, {"worker_type": wt})]
    return allowed if len(allowed) < len(WORKER_TYPES) else None


def header_of(field: dict) -> str:
    return f"{field['label']} *" if always_required(field) else field["label"]


def _norm(h: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(h or "").replace("*", "").strip().lower()).strip("_")


def header_map() -> dict[str, str]:
    """Normalised header (label or field key) -> field key."""
    out: dict[str, str] = {}
    for f in import_fields():
        out[_norm(f["label"])] = f["key"]
        out[_norm(f["key"])] = f["key"]
    out.update({"plant": "branch_id", "department": "department_id", "designation": "designation_id", "grade": "grade_id", "shift": "shift_id",
                "reporting_manager": "reporting_manager_id", "manager": "reporting_manager_id", "name": "full_name",
                "workforce_id": "employee_code", "employee_id": "employee_code", "employee_code": "employee_code",
                "worker_category": "worker_type",
                # Older sheets: "Aadhaar (last 4)" still imports into the last-4 field; "Aadhaar" = the full number.
                "aadhaar_last_4": "aadhaar_last4", "aadhaar_last4": "aadhaar_last4", "aadhaar": "aadhaar_number"})
    # An older sheet that still has e.g. a Shift column: listed as an unknown column and ignored.
    return {h: k for h, k in out.items() if k not in NOT_IMPORTED}


def required_by_category() -> dict[str, list[str]]:
    """Worker category -> labels of the columns a normal save requires (with the file's defaults applied)."""
    out = {}
    for wt in WORKER_TYPES:
        ctx = {"worker_type": wt, "has_login": False, "employment_type": rules.DEFAULTS.get(wt, {}).get("employment_type"),
               "employment_status": "active", "probation_status": "not_applicable",
               "safety_induction_status": rules.DEFAULTS.get(wt, {}).get("safety_induction_status"),
               "medical_clearance_status": rules.DEFAULTS.get(wt, {}).get("medical_clearance_status")}
        out[wt] = [f["label"] for f in import_fields()
                   if rules.matches(f["visible"], ctx) and rules.applies(f["required"], ctx)]  # NOT_IMPORTED never listed
    return out


# ------------------------------------------------------------------ reading the file

def read_rows(filename: str | None, raw: bytes) -> tuple[list[str], list[tuple[int, dict[str, Any]]], list[str]]:
    """(field keys found, [(excel row number, {field key: raw cell value})], unknown headers)."""
    check_import_bytes(raw, filename)
    name = (filename or "").lower()
    if not name.endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=422, detail="Upload an Excel file (.xlsx). Download the template from this window to start from the right columns.")
    from openpyxl import load_workbook
    try:
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception:
        raise HTTPException(status_code=422, detail="Could not open the Excel file. Save it again as .xlsx (Excel Workbook) and try again.") from None
    ws = wb["Employees"] if "Employees" in wb.sheetnames else wb.worksheets[0]
    lines = list(islice(ws.iter_rows(values_only=True), row_limit(MAX_ROWS)))
    if not lines:
        raise HTTPException(status_code=422, detail="The file is empty. Download the template, fill one employee per row under the header row, and upload it.")
    hmap = header_map()
    keys: list[str | None] = []
    unknown: list[str] = []
    for h in lines[0]:
        k = hmap.get(_norm(h))
        keys.append(k)
        if h not in (None, "") and k is None:
            unknown.append(str(h))
    if "full_name" not in keys or "worker_type" not in keys:
        raise HTTPException(
            status_code=422,
            detail="The header row has no 'Full Name' or 'Worker Category' column. Download the template and keep its header row as it is.")
    rows: list[tuple[int, dict[str, Any]]] = []
    for n, line in enumerate(lines[1:], start=2):
        cells = {k: v for k, v in zip(keys, line) if k is not None}
        if all(v is None or (isinstance(v, str) and not v.strip()) for v in cells.values()):
            continue
        rows.append((n, cells))
    if len(rows) > MAX_ROWS:
        raise HTTPException(status_code=422, detail=too_many_rows_message(MAX_ROWS))
    if not rows:
        raise HTTPException(status_code=422, detail="The file has no employee rows. Fill one employee per row under the header row.")
    return [k for k in keys if k], rows, unknown


def _text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, (datetime, date)):
        return v.strftime("%d-%m-%Y")
    return str(v).strip()


def _date(v: Any) -> date | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = _text(v)
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d", "%d-%b-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"'{s}' is not a date. Write it as {DATE_FORMAT_HINT}.")


def _choice(raw: str, options: dict[str, str], what: str, extra: dict[str, str] | None = None) -> str:
    """Code or label (case-insensitive; the label's part before ' / ' also counts)."""
    key = raw.strip().lower()
    for code, label in options.items():
        lab = label.lower()
        if key in (code.lower(), lab, lab.split(" / ")[0].strip(), lab.replace(" / ", "/")):
            return code
    if extra and key in extra:
        return extra[key]
    raise ValueError(f"'{raw}' is not a valid {what}. Use one of: {', '.join(options.values())}.")


def _yes_no(raw: str, what: str) -> bool:
    key = raw.strip().lower()
    if key in ("yes", "y", "true", "1"):
        return True
    if key in ("no", "n", "false", "0"):
        return False
    raise ValueError(f"'{raw}' is not valid for {what}. Write Yes or No.")


# ------------------------------------------------------------------ masters

class Masters:
    """Plants, departments, grades, shifts and managers, loaded once per file."""

    def __init__(self, db: Session):
        self.db = db
        self.branches = db.query(Branch).order_by(Branch.name).all()
        self.departments = db.query(Department).order_by(Department.name).all()
        self.grades = db.query(HrGrade).order_by(HrGrade.code).all()
        self.designations = db.query(HrDesignation).order_by(HrDesignation.code).all()
        self.shifts = db.query(HrShift).order_by(HrShift.code).all()
        self.branch_name = {b.id: b.name for b in self.branches}

    def plant(self, raw: str) -> int:
        key = raw.strip().lower()
        hits = [b for b in self.branches if key in ((b.code or "").lower(), (b.name or "").strip().lower())]
        if len(hits) == 1:
            return hits[0].id
        if hits:
            raise ValueError(f"Plant '{raw}' matches several plants. Write the plant code instead (see the Instructions sheet).")
        raise ValueError(f"Plant '{raw}' is not in Organization › Plants. Use a plant name or code from the Instructions sheet.")

    def department(self, raw: str, plant_id: int | None) -> int:
        key = raw.strip().lower()
        hits = [d for d in self.departments if key in ((d.name or "").strip().lower(), (d.code or "").lower())]
        if not hits:
            raise ValueError(f"Department '{raw}' is not in Organization › Departments. Use a department from the Instructions sheet.")
        if plant_id:
            own = [d for d in hits if d.branch_id == plant_id] or [d for d in hits if d.branch_id is None]
            if len(own) == 1:
                return own[0].id
            if len(own) > 1:
                raise ValueError(f"Department '{raw}' exists more than once for this plant. Write its department code instead.")
            # Only in other plants: hand it to the save, which reports the plant mismatch in full.
            return hits[0].id
        if len(hits) == 1:
            return hits[0].id
        plants = ", ".join(sorted({self.branch_name.get(d.branch_id, "every plant") for d in hits}))
        raise ValueError(f"Department '{raw}' exists in several plants ({plants}). Fill in the Plant / Site column so the right one is picked.")

    def _master(self, raw: str, rows: list, what: str, where: str) -> int:
        key = raw.strip().lower()
        by_code = [r for r in rows if (r.code or "").lower() == key]
        hits = by_code or [r for r in rows if (r.name or "").strip().lower() == key]
        if len(hits) == 1:
            return hits[0].id
        if hits:
            raise ValueError(f"{what} '{raw}' matches several {what.lower()}s by name. Write the {what.lower()} code instead.")
        raise ValueError(f"{what} '{raw}' is not in {where}. Use a code from the Instructions sheet.")

    def designation(self, raw: str) -> int:
        return self._master(raw, self.designations, "Designation", "HR › Masters › Designations")

    def grade(self, raw: str) -> int:
        return self._master(raw, self.grades, "Grade", "HR › Masters › Grades")

    def shift(self, raw: str) -> int:
        return self._master(raw, self.shifts, "Shift", "HR › Masters › Shifts")

    def manager(self, raw: str) -> int:
        key = raw.strip()
        if "@" in key:
            u = self.db.query(User).filter(func.lower(User.email) == key.lower()).first()
            if u is None:
                raise ValueError(f"No portal user has the email '{key}'. Check the manager's work email, or write their employee code.")
            return u.id
        p = self.db.query(HrEmployeeProfile).filter(func.upper(HrEmployeeProfile.employee_code) == key.upper()).first()
        if p is None:
            raise ValueError(f"No employee has the code '{key}'. Check the manager's employee code in HR › Employees, or write their work email.")
        if p.user_id is None:
            raise ValueError(f"{p.full_name or key} ({key}) has no portal login, so they can't be a reporting manager. "
                             "Pick a manager who signs in to the portal.")
        return p.user_id


# ------------------------------------------------------------------ one row

def _label(key: str) -> str:
    f = rules.FIELDS_BY_KEY.get(key)
    return f["label"] if f else key.replace("_", " ").capitalize()


def build_payload(cells: dict[str, Any], m: Masters) -> tuple[dict[str, Any], list[dict]]:
    """Cell values -> HrWorkerCreate data (ids resolved, category defaults applied) + per-column errors."""
    data: dict[str, Any] = {}
    errors: list[dict] = []

    def err(key: str, msg: str) -> None:
        errors.append({"column": _label(key), "message": msg})

    # Worker category first: it decides the defaults.
    wt_raw = _text(cells.get("worker_type"))
    worker_type = None
    if not wt_raw:
        err("worker_type", f"Worker Category is empty. Fill in one of: {', '.join(WORKER_TYPES.values())}.")
    else:
        try:
            worker_type = _choice(wt_raw, WORKER_TYPES, "worker category",
                                  {"office": "office", "workshop": "factory", "cleaning": "housekeeping"})
            data["worker_type"] = worker_type
        except ValueError as e:
            err("worker_type", str(e))

    plant_id = None
    if _text(cells.get("branch_id")):
        try:
            plant_id = m.plant(_text(cells["branch_id"]))
            data["branch_id"] = plant_id
        except ValueError as e:
            err("branch_id", str(e))

    for key, raw in cells.items():
        if key in ("worker_type", "branch_id"):
            continue
        only = only_for_categories(rules.FIELDS_BY_KEY[key]) if key in rules.FIELDS_BY_KEY else None
        if only and worker_type and worker_type not in only and (_text(raw) or isinstance(raw, (date, datetime))):
            err(key, f"{_label(key)} is only for {', '.join(WORKER_TYPES[w] for w in only)}. This row's Worker Category is "
                     f"{WORKER_TYPES[worker_type]} - leave the cell blank, or change the Worker Category.")
            continue
        if key in _DATE_KEYS:
            try:
                d = _date(raw)
            except ValueError as e:
                err(key, str(e))
                continue
            if d is not None:
                data[key] = d
            continue
        s = _text(raw)
        if not s:
            continue
        try:
            if key == "department_id":
                data[key] = m.department(s, plant_id)
            elif key == "designation_id":
                data[key] = m.designation(s)
            elif key == "grade_id":
                data[key] = m.grade(s)
            elif key == "shift_id":
                data[key] = m.shift(s)
            elif key == "reporting_manager_id":
                data[key] = m.manager(s)
            elif key == "employment_type":
                data[key] = _choice(s, rules.FORM_EMPLOYMENT_TYPES, "employment type", {"apprentice": "trainee"})
            elif key == "employment_status":
                code = _choice(s, STATUS_LABELS, "employment status")
                if code == "exited":
                    raise ValueError("An import can't add someone as Exited. Import them as Active or On notice, then record the exit on their record.")
                data[key] = code
            elif key == "probation_status":
                data[key] = _choice(s, PROBATION_STATUSES, "probation status")
            elif key == "attendance_policy":
                data[key] = _choice(s, ATTENDANCE_POLICIES, "attendance policy")
            elif key in ("safety_induction_status", "medical_clearance_status"):
                data[key] = _choice(s, CLEARANCE_STATUSES[key], _label(key).lower())
            elif key in ("ot_eligible", "pf_applicable", "esic_applicable"):
                data[key] = _yes_no(s, _label(key))
            elif key == "emergency_contact_relation":
                hit = next((r for r in rules.EMERGENCY_RELATIONS if r.lower() == s.lower()), None)
                if hit is None:
                    raise ValueError(f"'{s}' is not in the relationship list. Use one of: {', '.join(rules.EMERGENCY_RELATIONS)}.")
                data[key] = hit
            elif key == "aadhaar_last4" and s.isdigit() and len(s) < 4:
                data[key] = s.zfill(4)  # Excel dropped the leading zero
            else:
                data[key] = s
        except ValueError as e:
            err(key, str(e))

    # The form's starting values: category defaults, then Active / Not applicable.
    for k, v in rules.DEFAULTS.get(worker_type or "", {}).items():
        if k != "portal_access":
            data.setdefault(k, v)
    data.setdefault("employment_status", "active")
    data.setdefault("probation_status", "not_applicable")
    return data, errors


def _detail(exc: HTTPException) -> str:
    d = exc.detail
    if isinstance(d, str):
        return d
    if isinstance(d, dict):
        return str(d.get("message") or d.get("detail") or d)
    return str(d)


def _pydantic_errors(exc: ValidationError) -> list[dict]:
    out = []
    for e in exc.errors():
        key = str(e["loc"][0]) if e.get("loc") else ""
        msg = str(e.get("msg", "")).removeprefix("Value error, ")
        if e.get("type") == "string_too_long":
            msg = f"Too long — keep it to {e.get('ctx', {}).get('max_length')} characters."
        out.append({"column": _label(key) if key else None, "message": msg})
    return out


def run_import(db: Session, filename: str | None, raw: bytes, actor: User, commit: bool) -> dict:
    """Validate (and on commit, save) every row. Each row runs the real Add Employee save in a savepoint."""
    from app.modules.hr.routes.employees import _check_visibility, _drop_ungranted
    from app.modules.hr.services.approvals import ensure_worker_in_scope

    _keys, rows, unknown = read_rows(filename, raw)
    masters = Masters(db)
    seen_codes: dict[str, int] = {}
    out_rows: list[dict] = []
    created = 0

    for row_no, cells in rows:
        name = _text(cells.get("full_name"))
        data, errors = build_payload(cells, masters)
        wt = data.get("worker_type")
        entry: dict[str, Any] = {"row": row_no, "name": name, "worker_type": wt,
                                 "worker_type_label": WORKER_TYPES.get(wt or "", _text(cells.get("worker_type")) or None),
                                 "employee_code": data.get("employee_code"), "profile_id": None}
        code = (data.get("employee_code") or "").upper()
        if code and code in seen_codes:
            errors.append({"column": _label("employee_code"),
                           "message": f"{_label('employee_code')} '{code}' is already used on row {seen_codes[code]} of this file. Give each person their own ID,."})
        if not errors:
            try:
                payload = HrWorkerCreate(**data)
            except ValidationError as exc:
                errors.extend(_pydantic_errors(exc))
        if not errors:
            sp = db.begin_nested()
            try:
                _drop_ungranted(actor, payload, creating=True)
                _check_visibility(actor, payload, None)
                profile = svc.upsert_worker(db, None, payload, actor, skip_required=NOT_IMPORTED)
                ensure_worker_in_scope(db, actor, profile)
                if commit:
                    sp.commit()
                    entry["employee_code"] = profile.employee_code
                    entry["profile_id"] = profile.id
                    created += 1
                else:
                    sp.rollback()
            except HTTPException as exc:
                sp.rollback()
                errors.append({"column": None, "message": _detail(exc)})
            except Exception as exc:  # a DB constraint etc. — report it on the row, keep the others
                sp.rollback()
                errors.append({"column": None, "message": f"Could not save this row ({type(exc).__name__}). Check the values, or add this person from + Add Employee to see the exact problem."})
        if not errors and code:
            seen_codes[code] = row_no
        entry["status"] = "error" if errors else "ok"
        entry["errors"] = errors
        out_rows.append(entry)

    if commit:
        db.commit()
    ok = sum(1 for r in out_rows if r["status"] == "ok")
    return {
        "total": len(out_rows), "ok": ok, "errors": len(out_rows) - ok, "created": created, "committed": commit,
        "unknown_columns": unknown, "rows": out_rows,
    }


# ------------------------------------------------------------------ template

def build_template(db: Session) -> bytes:
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    fields = import_fields()
    wb = Workbook()
    ws = wb.active
    ws.title = "Employees"
    ws.append([header_of(f) for f in fields])
    bold, fill = Font(bold=True), PatternFill("solid", fgColor="FDF1E6")
    for cell in ws[1]:
        cell.font = bold
        cell.fill = fill
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    last = MAX_ROWS + 1
    grey = PatternFill("solid", fgColor="D9D9D9")
    wt_col = next((get_column_letter(i) for i, f in enumerate(fields, start=1) if f["key"] == "worker_type"), None)
    for i, f in enumerate(fields, start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = max(14, min(34, len(f["label"]) + 6))
        if f["key"] in TEXT_KEYS or f["key"] in _DATE_KEYS:
            # Text cells keep leading zeros and stop Excel turning 05-01-2026 into a US date.
            for r in range(2, last + 1):
                ws[f"{col}{r}"].number_format = "@"
        lists = {
            "worker_type": list(WORKER_TYPES.values()),
            "employment_type": list(rules.FORM_EMPLOYMENT_TYPES.values()),
            "employment_status": [STATUS_LABELS[s] for s in IMPORT_STATUSES],
            "probation_status": list(PROBATION_STATUSES.values()),
            "ot_eligible": ["Yes", "No"],
            "pf_applicable": ["Yes", "No"],
            "esic_applicable": ["Yes", "No"],
            "gender": list(GENDER_LABELS.values()),
            "blood_group": list(BLOOD_GROUPS),
            "marital_status": list(MARITAL_LABELS.values()),
            "attendance_policy": list(ATTENDANCE_POLICIES.values()),
            "emergency_contact_relation": list(rules.EMERGENCY_RELATIONS),
        }.get(f["key"])
        if lists and len(",".join(lists)) < 250:
            dv = DataValidation(type="list", formula1='"' + ",".join(lists) + '"', allow_blank=True, showErrorMessage=False)
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}{last}")
        only = only_for_categories(f) if wt_col else None
        if only:
            # Column only for some categories: greyed out and locked on rows of any other category.
            names = ", ".join(WORKER_TYPES[w] for w in only)
            ws[f"{col}1"].comment = Comment(f"Only for: {names}. Leave blank for other worker categories.", "Portal")
            ok = "OR(" + ",".join(f'${wt_col}2="{v}"' for w in only for v in (WORKER_TYPES[w], w)) + ")"
            ws.conditional_formatting.add(
                f"{col}2:{col}{last}", FormulaRule(formula=[f'AND(${wt_col}2<>"",NOT({ok}))'], fill=grey))
            if not lists:
                lock = DataValidation(type="custom", formula1=f'OR(${wt_col}2="",{ok})', allow_blank=True, showErrorMessage=True,
                                      errorTitle="Not for this worker category",
                                      error=f"{f['label']} is only for: {names}. Leave it blank for this row.")
                ws.add_data_validation(lock)
                lock.add(f"{col}2:{col}{last}")
    ws.freeze_panes = "B2"
    ws.row_dimensions[1].height = 32

    ins = wb.create_sheet("Instructions")
    ins.column_dimensions["A"].width = 34
    ins.column_dimensions["B"].width = 50
    ins.column_dimensions["C"].width = 60

    def head(text: str) -> None:
        ins.append([])
        ins.append([text])
        ins.cell(row=ins.max_row, column=1).font = Font(bold=True, size=12)

    ins.append(["Bulk add employees — how to fill this file"])
    ins.cell(row=1, column=1).font = Font(bold=True, size=14)
    for line in (
        "One employee per row on the 'Employees' sheet. Keep the header row as it is.",
        "Columns marked * are needed for every employee. Other columns are needed only for some worker categories — see 'Required columns by worker category' below.",
        f"Dates: {DATE_FORMAT_HINT}.",
        f"At most {MAX_ROWS:,} employees per file. These records have no portal login.",
        "Upload the file in HR › Employees › Import from Excel. You see every row checked before anything is saved; rows with a problem are skipped.",
    ):
        ins.append([line])

    head("Columns")
    ins.append(["Column", "What to write", ""])
    for f in fields:
        ins.append([header_of(f), COLUMN_HINTS.get(f["key"], ""), f.get("why", "")])

    head("Required columns by worker category")
    for wt, labels in required_by_category().items():
        ins.append([WORKER_TYPES[wt], ", ".join(labels)])

    def values(title: str, items: list[tuple[str, str]]) -> None:
        head(title)
        for a, b in items:
            ins.append([a, b])

    values("Worker categories", [(v, "") for v in WORKER_TYPES.values()])
    values("Employment types", [(v, "") for v in rules.FORM_EMPLOYMENT_TYPES.values()])
    values("Employment statuses", [(STATUS_LABELS[s], "") for s in IMPORT_STATUSES])
    values("Attendance policies", [(v, "") for v in ATTENDANCE_POLICIES.values()])
    values("Gender", [(v, "") for v in GENDER_LABELS.values()])
    values("Blood groups", [(v, "") for v in BLOOD_GROUPS])
    values("Marital status", [(v, "") for v in MARITAL_LABELS.values()])
    values("Emergency contact relationship", [(v, "") for v in rules.EMERGENCY_RELATIONS])

    m = Masters(db)
    head("Plants (write the name or the code)")
    ins.append(["Name", "Code"])
    for b in m.branches:
        ins.append([b.name, b.code])
    head("Departments (must belong to the employee's plant)")
    ins.append(["Department", "Plant", "Code"])
    for d in m.departments:
        ins.append([d.name, m.branch_name.get(d.branch_id, "Every plant") if d.branch_id else "Every plant", d.code])
    head("Designations (write the name or the code)")
    ins.append(["Name", "Code"])
    for d in m.designations:
        if d.is_active:
            ins.append([d.name, d.code])
    head("Grades (write the code)")
    ins.append(["Code", "Name"])
    for g in m.grades:
        if getattr(g, "is_active", True):
            ins.append([g.code, g.name])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
