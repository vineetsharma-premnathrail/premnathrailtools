"""HR › Employees › Import from Excel: template, preview (nothing saved) and commit.

Registered in main.py BEFORE the employees router, so /hr/employees/import/... is never read as
/hr/employees/{user_id}. Gate: HR › Employees with the Create action — the same as Add Employee
(POST /hr/employees/workers). No emails or notifications are sent for imported records."""
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.import_limits import read_import_upload
from app.core.permissions import ensure_tab_action
from app.db.session import get_db
from app.modules.hr.services import employee_import as imp
from app.modules.hr.services.access import require_hr_tab
from app.modules.main.models.user import User

router = APIRouter(prefix="/hr/employees/import", tags=["HR"])

require_hr = require_hr_tab("employees")


def require_employee_create(user: User = Depends(require_hr)) -> User:
    """HR › Employees + the Create action (what + Add Employee needs)."""
    ensure_tab_action(user, "hr", "employees", "create")
    return user


@router.get("/template")
async def employee_import_template(db: Session = Depends(get_db), _user: User = Depends(require_employee_create)):
    """Excel template: one column per field still asked on the Add Employee form, plus an
    Instructions sheet with the allowed values, plants, departments, grades and shifts."""
    return Response(
        content=imp.build_template(db),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="employee_import_template.xlsx"'},
    )


@router.post("/preview")
async def employee_import_preview(file: UploadFile = File(...), db: Session = Depends(get_db),
                                  user: User = Depends(require_employee_create)):
    """Check every row exactly as a normal save would — nothing is saved."""
    raw = await read_import_upload(file)
    try:
        return imp.run_import(db, file.filename, raw, user, commit=False)
    finally:
        db.rollback()


@router.post("/commit")
async def employee_import_commit(file: UploadFile = File(...), db: Session = Depends(get_db),
                                 user: User = Depends(require_employee_create)):
    """Save the rows that pass (each through the Add Employee save); rows with a problem are skipped and listed."""
    raw = await read_import_upload(file)
    return imp.run_import(db, file.filename, raw, user, commit=True)
