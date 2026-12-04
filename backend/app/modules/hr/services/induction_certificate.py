"""HR › Employees — company Induction certificate.

Once HR records an employee's induction as Completed (profile
safety_induction_status = "completed" with its date), the company certificate
can be generated. It follows the portal rule for generated documents: a Word
document of record (managed documents, "Save & Edit in Word") with the PDF as
the secondary copy. The PDF is rendered from the Word document once one
exists (SharePoint converts it), otherwise straight from the record — the same
bytes the in-app Preview shows and Download saves.

Who may see it: HR with Employees › Documents › Download (export) for that
employee's data scope; editing the Word document needs Documents › Upload
(create).
"""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.permissions import ensure_feature_action
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.main.models.user import User

ENTITY = "hr_induction_certificate"
COMPLETED = "completed"


def load_profile(db: Session, profile_id: int, viewer: User) -> HrEmployeeProfile:
    """The employee record, after the viewer's data-scope check (portal account or record without one)."""
    from app.modules.hr.services.approvals import ensure_employee_in_scope, ensure_worker_in_scope

    profile = db.get(HrEmployeeProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Employee record #{profile_id} does not exist. It may have been removed — "
                                                    "go back to the Employees list and refresh.")
    if profile.user_id is not None:
        target = db.get(User, profile.user_id)
        if target is None:
            raise HTTPException(status_code=404, detail=f"The portal account behind employee record #{profile_id} no longer exists.")
        ensure_employee_in_scope(db, viewer, target)
    else:
        ensure_worker_in_scope(db, viewer, profile)
    return profile


def employee_name(db: Session, profile: HrEmployeeProfile) -> str:
    user = db.get(User, profile.user_id) if profile.user_id else None
    return profile.full_name or (user.name if user else None) or f"Employee record #{profile.id}"


def ensure_completed(db: Session, profile: HrEmployeeProfile) -> date:
    """The induction date — or a 409 saying what HR must record first."""
    name = employee_name(db, profile)
    if (profile.safety_induction_status or "") != COMPLETED:
        raise HTTPException(status_code=409, detail=f"{name}'s induction isn't marked Completed, so there is no certificate yet. "
                                                    "Edit the employee, set Induction to Completed with its date, then try again.")
    if not profile.safety_induction_date:
        raise HTTPException(status_code=409, detail=f"{name}'s induction is marked Completed but has no date. Edit the employee, "
                                                    "enter the induction date, then try again.")
    return profile.safety_induction_date


def revision(profile: HrEmployeeProfile) -> int:
    """Changes when the induction date changes, so a Word copy made for an older
    date stops being the document of record and the next one is rebuilt."""
    return profile.safety_induction_date.toordinal() if profile.safety_induction_date else 0


def certificate_spec(db: Session, profile: HrEmployeeProfile) -> dict:
    """Spec for quality/reports/render (render_docx / render_pdf)."""
    from app.modules.hr.models.masters import HrDesignation
    from app.modules.hr.services.lookup import branch_names, department_names
    from app.modules.organization.models.branch import Branch
    from app.modules.organization.models.company import Company

    done_on = ensure_completed(db, profile)
    name = employee_name(db, profile)
    branch = db.get(Branch, profile.branch_id) if profile.branch_id else None
    company = db.get(Company, branch.company_id) if branch and branch.company_id else db.query(Company).first()
    company_name = ((company.legal_name or company.name) if company else None) or "the company"
    designation = db.get(HrDesignation, profile.designation_id) if profile.designation_id else None
    dept = department_names(db).get(profile.department_id) if profile.department_id else None
    plant = branch_names(db).get(profile.branch_id) if profile.branch_id else None
    number = f"IND-{profile.employee_code or profile.id}"
    return {
        "title": "INDUCTION CERTIFICATE",
        "number": number,
        "intro": f"This is to certify that {name} has completed the company induction programme of {company_name} "
                 f"on {done_on:%d-%m-%Y}, covering the company's rules, safety at work, the use of protective equipment "
                 "and the emergency procedures of the workplace.",
        "facts": [
            ("Name", name),
            ("Employee ID", profile.employee_code),
            ("Father's name", getattr(profile, "father_name", None)),
            ("Designation", designation.name if designation else None),
            ("Department", dept),
            ("Plant", plant),
            ("Date of joining", profile.date_of_joining.strftime("%d-%m-%Y") if profile.date_of_joining else None),
            ("Induction completed on", done_on.strftime("%d-%m-%Y")),
        ],
        "sections": [],
        "statement": "Certified that the particulars above are correct as per the records of the company.",
        "remarks": None,
        "signatures": [("Employee", None), ("Trainer / HR", None), ("Authorised signatory", None)],
    }


def certificate_filename(profile: HrEmployeeProfile) -> str:
    return f"Induction-Certificate-{profile.employee_code or profile.id}"


def _target(db: Session, entity_id: int, user: User, modify: bool):
    from app.modules.main.services import managed_documents
    from app.modules.quality.reports.render import render_docx

    ensure_feature_action(user, "hr", "employees", "documents", "create" if modify else "export")
    profile = load_profile(db, entity_id, user)
    spec = certificate_spec(db, profile)
    return managed_documents.DocumentTarget(
        entity_id=profile.id, revision=revision(profile), title=f"Induction certificate {spec['number']}",
        folder=managed_documents.sharepoint_folder("HR", "Induction", spec["number"]),
        filename_stem=managed_documents.safe_filename(certificate_filename(profile)),
        build_docx=lambda: render_docx(spec),
    )


try:  # managed Word documents framework (main/services/managed_documents.py)
    from app.modules.main.services import managed_documents as _md
except ImportError:  # pragma: no cover
    _md = None

if _md:
    _md.register(_md.DocumentAdapter(entity_type=ENTITY, app="hr", load=_target))
