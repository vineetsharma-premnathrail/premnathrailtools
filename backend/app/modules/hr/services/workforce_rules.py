"""Dynamic workforce form — field rules (SAP "screen modification" for the HR
master, coded instead of admin-configured).

One form serves office staff, factory / workshop labour, housekeeping and
contract labour. Which fields show and which are mandatory depends on the
record itself (worker category, employment type, status, probation status,
portal access), so the rules live here once:

- the frontend fetches them (GET /hr/employees/form-rules) and shows / stars
  fields live as HR fills the form;
- the backend enforces them on save (services/employees.finalize_record), so
  an API caller can't skip a mandatory field.

Worker category, employment type, designation, employment status and
probation status are five separate fields — each answers one question.

Each field documents why it exists, which process consumes it and who may
edit it, so the form explains itself (hint text) and an auditor can trace
every input to its use.

A condition is a list of clauses; a clause is {field: [allowed values]} and
matches when every field in it has one of its values. The condition is true
when ANY clause matches. None = always. Pseudo-fields in the context:
`has_login` (the record is linked to a portal account).

Required levels:
- required: blocks a normal save (a draft may skip it);
- complete: never blocks, but leaves the record "Incomplete" until filled —
  for paperwork that legitimately arrives after joining.
"""
from __future__ import annotations

from datetime import date

from app.modules.hr.models.employee_profile import (
    ATTENDANCE_POLICIES, CLEARANCE_STATUSES, EMPLOYMENT_STATUSES, PROBATION_STATUSES, VERIFICATION_STATUSES, WORKER_TYPES,
)

NON_OFFICE = ["factory", "housekeeping", "pantry", "contract", "other"]
SHOP_FLOOR = ["factory", "housekeeping", "pantry", "contract"]
DIRECT = ["office", "factory", "housekeeping", "pantry", "other"]   # on our own rolls
NO_LOGIN = {"has_login": [False]}
CONTRACT_PERIOD = [{"employment_type": ["fixed_term", "contract"]}, {"worker_type": ["contract"]}]
NEVER: list[dict] = []   # visible=NEVER: kept on older records, no longer asked on the form (owner, 2026-12-03)
# The company takes no labour through contractors (owner, 2026-12-04): Contract labour is no longer offered and the
# contractor fields are not asked. Older records keep their category and contractor details.
FORM_WORKER_TYPES = {k: v for k, v in WORKER_TYPES.items() if k != "contract"}

# Employment types the form offers. Fixed-term and Contractual were removed (owner, 2026-12-03); older records
# may still hold fixed_term / contract / intern / consultant and keep showing them.
FORM_EMPLOYMENT_TYPES = {"permanent": "Permanent", "trainee": "Trainee / Apprentice"}
EMERGENCY_RELATIONS = ("Spouse", "Father", "Mother", "Brother", "Sister", "Son", "Daughter", "Guardian", "Friend", "Other")

SECTIONS = {
    "classification": "Workforce Information",
    "organization": "Employment & Organisation",
    "personal": "Contact & Personal Information",
    "documents": "Documents",
    "compliance": "Statutory & Compliance",
    "exit": "Exit",
    "admin": "HR Administration",
}

HR = "HR (Employees: create / edit)"

FIELDS: list[dict] = [
    # ── 1. workforce information
    dict(key="employee_code", label="Employee ID", section="classification", required=None,
         why="HR's own unique ID for the person, on rosters and statutory registers. HR types it (no automatic number). It is not the biometric machine code - that is the Attendance ID beside it.",
         used_by="Punch / roster CSV import, registers, search."),
    # The form asks the name in three parts (form_only: not separate Excel-import columns — the import's
    # Full Name is split into them). full_name is composed from the parts on save.
    dict(key="first_name", label="First Name", section="classification", visible=[NO_LOGIN], required=[NO_LOGIN], form_only=True,
         why="First name as on Aadhaar. Account holders take their name from the portal account.",
         used_by="Every HR list, register and document."),
    dict(key="middle_name", label="Middle Name", section="classification", visible=[NO_LOGIN], form_only=True,
         why="Middle name as on Aadhaar, if any.", used_by="Every HR list, register and document."),
    dict(key="last_name", label="Last Name", section="classification", visible=[NO_LOGIN], form_only=True,
         why="Surname as on Aadhaar. Leave blank if the person has none.", used_by="Every HR list, register and document."),
    dict(key="full_name", label="Full Name", section="classification", visible=[NO_LOGIN], required=[NO_LOGIN], import_only=True,
         why="Name as on Aadhaar. Account holders take their name from the portal account.",
         used_by="Every HR list, register and document."),
    dict(key="worker_type", label="Worker Category", section="classification", required=None,
         why="Who the person is to the company — decides which fields, documents and workflows apply.",
         used_by="This form's rules, employee list filter, headcount."),
    dict(key="employment_type", label="Employment Type", section="classification", required=None,
         why="Terms of employment — permanent or trainee / apprentice.",
         used_by="Contract-expiry checks, headcount, documents required."),
    dict(key="employment_status", label="Employment Status", section="classification", required=None,
         why="Where the person is in the lifecycle; 'Exited' removes them from active headcount.",
         used_by="Headcount, attendance, exit handling, portal sign-in block for exited staff."),
    dict(key="date_of_joining", label="Date of Joining", section="classification", required=None,
         why="Start of service — tenure, probation, leave accrual and gratuity eligibility count from it.",
         used_by="Leave accrual, probation, service registers."),
    # ── 2. employment & organisation
    dict(key="branch_id", label="Plant / Site", section="organization", required=[{"worker_type": NON_OFFICE}],
         why="Which plant they work at — sets the holiday calendar, working days and HR data access — or a site (e.g. a customer's yard "
             "for contract labour). A new site is typed once with '+ Add site' in the list and offered next time.",
         used_by="Attendance calendar, headcount by plant, HR data scope."),
    dict(key="department_id", label="Department", section="organization", required=[{"worker_type": ["office", "factory"]}],
         why="Reporting structure and department-head approvals. Only the departments of the chosen plant are offered.",
         used_by="Headcount, approvals routing, HR data scope."),
    # Shown again on the form (owner, 2026-12-12): standard list + typed.
    dict(key="designation_id", label="Designation", section="organization",
         why="Job title. Pick from the list or type a new one with '+ Add designation' — it is offered next time.",
         used_by="Directory, documents, headcount, approvals."),
    dict(key="grade_id", label="Grade", section="organization", why="Pay band / entitlement level.", used_by="Travel & expense entitlements."),
    dict(key="reporting_manager_id", label="Reporting Manager / Supervisor", section="organization",
         required=[{"worker_type": SHOP_FLOOR}],
         why="Shop-floor and contract staff need a named internal supervisor who answers for their attendance and safety. "
             "Picked from HR's employee records by Employee ID or name.",
         used_by="Approvals (leave, overtime), HR data scope 'assigned'."),
    dict(key="probation_status", label="Probation Status", section="classification", required=None,
         why="Probation is separate from employment type and status: a permanent employee can be on probation.",
         used_by="Probation reminders, HR > Lifecycle confirmation."),
    # One date (owner, 2026-12-04): probation ends on it and the person is confirmed from it.
    dict(key="probation_end_date", label="Probation End Date", section="classification",
         visible=[{"probation_status": ["on_probation", "confirmed"]}], required=[{"probation_status": ["on_probation", "confirmed"]}],
         why="Probation ends on this date and the person counts as confirmed from it (the confirmation date is the same date). "
             "HR is reminded before it ends.", used_by="Probation reminders, dashboard, service record."),
    dict(key="confirmation_date", label="Confirmation Date", section="organization", visible=NEVER,  # = probation_end_date
         why="When probation ended and the person was confirmed.", used_by="Service record."),
    dict(key="contract_start_date", label="Contract Start Date", section="organization", visible=CONTRACT_PERIOD, required=CONTRACT_PERIOD,
         why="Start of the fixed-term contract, or of deployment under the contractor's agreement.",
         used_by="Contract-validity checks."),
    dict(key="contract_end_date", label="Contract End Date", section="organization", visible=CONTRACT_PERIOD, required=CONTRACT_PERIOD,
         why="Nobody should work past their contract — the list flags expired contracts.",
         used_by="Contract-expiry flag on the employee list."),
    dict(key="shift_id", label="Shift", section="organization", required=[{"worker_type": SHOP_FLOOR}],
         why="Shop-floor attendance is judged against a shift (late-coming, overtime after shift hours).",
         used_by="Time evaluation, rosters, overtime."),
    dict(key="biometric_code", label="Biometric Code", section="organization", visible=NEVER,  # replaced 2026-12-08 by machine-wise Attendance IDs (hr_biometric_codes)
         why="This person's User ID on the eSSL biometric machines - the machine sends only this code with each punch.",
         used_by="Linking machine punches to the employee (Attendance › Biometric punches)."),
    dict(key="work_email", label="Work Email", section="classification", visible=[NO_LOGIN],  # Workforce section (owner, 2026-12-11)
         why="Company email, if the person has one. The record connects to the portal account with this email - "
             "on save if the account exists, else at the person's first portal sign-in. It never creates a Microsoft account.",
         used_by="Directory, org chart, letters."),
    dict(key="weekly_off", label="Weekly Off", section="organization",
         why="Staggered weekly offs (Factories Act s.52). Blank = the plant's working days.",
         used_by="Attendance calendar (weekly-off days)."),
    dict(key="attendance_policy", label="Attendance Policy", section="organization", visible=NEVER,
         why="How attendance is captured for this person. Recorded now; the attendance screens will use it in a later step.",
         used_by="(planned) Attendance capture."),
    # Not asked since 2026-12-04 (owner): everyone is eligible for overtime.
    dict(key="ot_eligible", label="Overtime Eligible", section="organization", visible=NEVER,
         why="Workers get overtime at twice the wage (Factories Act s.59); managerial staff usually don't.",
         used_by="Overtime claims and HR overtime generation — refused when 'No'."),
    # ── 3. contact & personal
    dict(key="personal_phone", label="Mobile Number", section="personal", required=[NO_LOGIN, {"worker_type": NON_OFFICE}],
         why="How to reach someone without a work email or portal login.", used_by="Emergency contact, shift changes."),
    dict(key="personal_email", label="Personal Email", section="personal", why="Contact after exit (F&F, documents).", used_by="Exit communication."),
    dict(key="father_name", label="Father's Name", section="personal", required=[{"worker_type": NON_OFFICE}],
         why="Family details — identifies the person on statutory registers (Register of Adult Workers, PF / ESIC forms).",
         used_by="Statutory registers, PF / ESIC nomination."),
    dict(key="date_of_birth", label="Date of Birth", section="personal", required=[{"worker_type": NON_OFFICE}],
         why="Age proof — the Factories Act bars children under 14 and needs a fitness certificate for 15–18 year olds on the shop floor.",
         used_by="Age check on save, Register of Adult Workers."),
    dict(key="gender", label="Gender", section="personal",
         why="Leave entitlements (maternity) and night-shift rules for women (Factories Act s.66).", used_by="Leave eligibility, statutory registers."),
    dict(key="blood_group", label="Blood Group", section="personal", why="First aid after an accident.", used_by="Safety incidents."),
    dict(key="marital_status", label="Marital Status", section="personal", why="Nomination and leave rules.", used_by="Statutory forms."),
    dict(key="current_address", label="Current Address", section="personal", complete=[{"worker_type": NON_OFFICE}],
         why="Local address for emergencies and police verification.", used_by="Emergency contact, verification."),
    dict(key="permanent_address", label="Permanent Address", section="personal", why="Statutory forms (PF / ESIC nomination).", used_by="Statutory forms."),
    dict(key="emergency_contact_name", label="Emergency Contact Name", section="personal", required=[{"worker_type": SHOP_FLOOR}],
         why="Who to call after a shop-floor accident.", used_by="Safety incidents."),
    dict(key="emergency_contact_relation", label="Emergency Contact Relationship", section="personal", required=[{"worker_type": SHOP_FLOOR}],
         why="Who the contact is to the employee.", used_by="Safety incidents."),
    dict(key="emergency_contact_phone", label="Emergency Contact Phone", section="personal", required=[{"worker_type": SHOP_FLOOR}],
         why="Who to call after a shop-floor accident.", used_by="Safety incidents."),
    # ── 4. portal access (only for records without an account yet)
    dict(key="portal_access", label="Portal Access", section="access", visible=NEVER,
         why="Whether this person signs in to the portal. No = an HR-only record without login.",
         used_by="Linking the HR record to a portal account."),
    dict(key="work_email_access", label="Work Email", section="access", visible=NEVER,  # asked in Personal now (2026-12-04)
         why="The company (Microsoft) email they sign in with. The record links to that account — now if it exists, else at first sign-in.",
         used_by="Portal account linking, sign-in."),
    dict(key="portal_role_id", label="Application Role", section="access", visible=NEVER,
         why="What they may do in the portal once linked — a role from Organization › Role & Permissions.",
         used_by="Permissions of the linked account."),
    # ── 5. contractor
    dict(key="contractor_name", label="Contractor Company", section="contractor", visible=NEVER, required=[{"worker_type": ["contract"]}],
         why="The labour contractor they come through. Under the CLRA Act, 1970 we pay their wages and PF/ESI if the contractor doesn't. Leave blank if on our own rolls.",
         used_by="Register of contractors, contractor compliance."),
    dict(key="contractor_worker_id", label="Contractor Worker ID", section="contractor", visible=NEVER,
         why="The ID on the contractor's own muster roll, to match their wage register.", used_by="Contractor wage-register check."),
    dict(key="contractor_contact_person", label="Contractor Contact Person", section="contractor", visible=NEVER,
         why="Who at the contractor answers for this worker.", used_by="Escalations."),
    dict(key="contractor_contact_phone", label="Contractor Contact Number", section="contractor", visible=NEVER,
         complete=[{"worker_type": ["contract"]}], why="Reach the contractor about absence, misconduct or an accident.", used_by="Escalations."),
    dict(key="contractor_agreement_ref", label="Agreement / Work Order Ref.", section="contractor", visible=NEVER,
         required=[{"worker_type": ["contract"]}],
         why="The agreement this worker is deployed under — needed to verify the contractor's licence and wage compliance.",
         used_by="Contractor compliance."),
    dict(key="contractor_verification", label="Contractor Verification", section="contractor", visible=NEVER,
         complete=[{"worker_type": ["contract"]}],
         why="HR's check of the contractor's papers for this worker (licence, PF/ESI cover). Pending keeps the record Incomplete.",
         used_by="Contractor compliance, record status."),
    # ── 6. documents (uploads — see DOCUMENTS)
    dict(key="documents", label="Documents", section="documents",
         why="Scanned copies of the joining paperwork, each verified by HR. A required document not uploaded and verified leaves the record Incomplete.",
         used_by="Record status, audits, statutory inspections."),
    # ── 7. statutory & compliance
    dict(key="pan_number", label="PAN", section="compliance", why="Income tax (TDS) — payroll in ADP uses it.", used_by="ADP payroll (reference)."),
    dict(key="aadhaar_number", label="Aadhaar Number", section="compliance",
         why="Full 12-digit Aadhaar for identity and PF / ESIC KYC. Shown masked (XXXX XXXX 1234); the eye button reveals it.",
         used_by="Identity verification, PF (UAN) and ESIC KYC."),
    # PF / ESIC Applicable not asked since 2026-12-04 (owner): HR simply types the UAN / ESIC number when one applies.
    dict(key="uan_number", label="UAN / PF Number", section="compliance",
         why="Provident Fund account number - fill it in when PF applies to the person; leave blank otherwise.", used_by="PF compliance."),
    dict(key="pf_applicable", label="PF Applicable", section="compliance", visible=NEVER,
         why="Whether PF is deducted for this person (Yes) or they are exempted / not covered (No).",
         used_by="Statutory compliance checks; UAN needed when Yes."),
    dict(key="esic_applicable", label="ESIC Applicable", section="compliance", visible=NEVER,
         why="Whether ESI covers this person (Yes) or they are exempted / above the wage limit (No).",
         used_by="Statutory compliance checks; ESIC number needed when Yes."),
    dict(key="esic_number", label="ESIC Number", section="compliance",
         why="ESI health cover number - fill it in when ESI applies to the person; leave blank otherwise.", used_by="ESI compliance."),
    dict(key="safety_induction_status", label="Induction", section="compliance", visible=[{"worker_type": NON_OFFICE}],
         required=[{"worker_type": SHOP_FLOOR}],
         why="Nobody goes on the shop floor before induction. Pending keeps the record Incomplete.", used_by="Safety compliance, record status."),
    dict(key="safety_induction_date", label="Induction Date", section="compliance", visible=[{"safety_induction_status": ["completed"]}],
         required=[{"safety_induction_status": ["completed"]}], why="When the induction was done.", used_by="Safety records."),
    dict(key="medical_clearance_status", label="Medical Clearance", section="compliance", visible=[{"worker_type": NON_OFFICE}],
         required=[{"worker_type": SHOP_FLOOR}],
         why="Pre-employment medical for shop-floor work; mandatory for 15–18 year olds (Factories Act s.69). Pending keeps the record Incomplete.",
         used_by="Age check, safety, record status."),
    dict(key="medical_fitness_date", label="Clearance Date", section="compliance", visible=[{"medical_clearance_status": ["cleared"]}],
         required=[{"medical_clearance_status": ["cleared"]}], why="Date on the fitness certificate.", used_by="Age check, safety records."),
    # ── exit
    # Filled automatically with today when the status becomes Exited and the date is blank (owner, 2026-12-04);
    # a Lifecycle Exit event of any type fills it with the event's last working day.
    dict(key="date_of_exit", label="Last Working Day", section="exit", visible=[{"employment_status": ["notice", "exited"]}],
         why="Ends service — stops attendance and counts towards F&F and gratuity.", used_by="Headcount, exit."),
    dict(key="exit_reason", label="Exit Reason", section="exit", visible=[{"employment_status": ["notice", "exited"]}],
         required=[{"employment_status": ["exited"]}],
         why="Attrition analysis and the service certificate.", used_by="Attrition reports."),
    dict(key="exit_clearance_done", label="Clearance Complete", section="exit",
         visible=[{"employment_status": ["notice", "exited"], "has_login": [False]}],
         required=[{"employment_status": ["exited"], "has_login": [False]}],
         why="Tools, PPE, ID card / gate pass returned and dues settled. Account holders clear through HR > Lifecycle instead.",
         used_by="Exit."),
    # ── admin
    dict(key="notes", label="HR Internal Notes", section="admin", why="Internal HR notes — never shown to the employee.", used_by="HR only."),
]
for _f in FIELDS:
    _f.setdefault("form_only", False)
    _f.setdefault("import_only", False)
    _f.setdefault("visible", None)
    _f.setdefault("required", [])
    _f.setdefault("complete", [])
    _f.setdefault("edit", HR)

FIELDS_BY_KEY = {f["key"]: f for f in FIELDS}

# Document types (user_documents.checklist_key). Several files per type are allowed.
# Address Proof and Medical Fitness Certificate removed from the list (owner, 2026-12-08): files
# uploaded under them earlier stay on the record and show with their stored document type.
DOCUMENTS = {
    "photo": "Employee Photo", "aadhaar": "Aadhaar Card", "identity_proof": "Identity Proof", "resume": "Resume / CV",
    "appointment_letter": "Appointment Letter", "employment_contract": "Signed Employment Contract",
    "education": "Education Certificates", "pan": "PAN Document", "uan_pf": "UAN / PF Documents", "esic": "ESIC Documents",
    "safety_training": "Safety Training Certificate", "police": "Police Verification",
    "bank": "Bank Details",
    "previous_employment": "Previous Employment Documents", "other": "Other Documents",
}
# Document type recorded on the file (same vocabulary as the Documents tab).
CHECKLIST_DOCUMENT_TYPES = {
    "photo": "Photograph", "aadhaar": "Aadhaar Card", "identity_proof": "ID Proof", "address_proof": "Address Proof", "resume": "Resume / CV",
    "appointment_letter": "Appointment Letter", "employment_contract": "Employment Contract", "education": "Educational Certificate",
    "pan": "PAN Card", "uan_pf": "PF Documents", "esic": "ESIC Documents", "medical": "Medical Certificate",
    "safety_training": "Safety Training Certificate", "police": "Police Verification", "bank": "Bank Details",
    "previous_employment": "Previous Employment", "other": "Other",
}
# What to upload for each document type — shown under the type picker so HR knows which paper is meant.
DOCUMENT_HELP = {
    "photo": "Recent passport-size colour photo, plain background, face clearly visible (JPG / PNG). Shown at the top of the record.",
    "aadhaar": "Aadhaar card, front and back. Prefer the masked Aadhaar (first 8 digits hidden) from the UIDAI site; enter the 12-digit Aadhaar number in Statutory & Compliance.",
    "identity_proof": "Another government photo ID if needed: Voter ID, Passport or Driving Licence. Both sides if printed on both.",
    "address_proof": "Current address proof: Aadhaar, Voter ID, Passport, electricity / water bill (last 3 months) or rent agreement.",
    "resume": "Latest CV / bio-data as submitted at joining.",
    "appointment_letter": "Appointment / offer letter signed by the employee on every page.",
    "employment_contract": "Signed employment contract (older fixed-term / contractual records).",
    "education": "Highest qualification mark sheet and certificate; ITI / diploma / degree as applicable.",
    "pan": "PAN card copy — the number must match the PAN entered in Statutory & Compliance.",
    "uan_pf": "UAN card or PF passbook / previous employer's PF transfer papers.",
    "esic": "ESIC e-pehchan card or registration slip.",
    "medical": "Pre-employment medical fitness certificate signed by a registered doctor (certifying surgeon for 15–18 year olds).",
    "safety_training": "Safety induction / training certificate with date and trainer's signature.",
    "police": "Police verification certificate from the local police station.",
    "bank": "Cancelled cheque or first page of the bank passbook showing name, account number and IFSC.",
    "previous_employment": "Papers from a past employer: experience letter, relieving letter, last 3 payslips, offer / appointment letter, Form 16 or service certificate. Enter the company name.",
    "other": "Any other paper — write what it is in Remarks.",
}
# Statutory / identity papers: hidden from the employee's own My HR view.
# previous_employment: payslips / Form 16 show salary.
SENSITIVE_DOCUMENTS = {"aadhaar", "identity_proof", "pan", "uan_pf", "esic", "bank", "medical", "police", "previous_employment"}
# No document is pre-required (owner, 2026-12-04): HR picks the type and uploads what the person has,
# so a record is never Incomplete for a missing paper. Same condition language as the fields if one is added back.
REQUIRED_DOCUMENTS: dict[str, list[dict] | None] = {}
# Sensible starting values for a new record, per worker type.
# Weekly off defaults to Sunday (owner, 2026-12-04); HR can change the days per person.
DEFAULTS = {
    "office": {"portal_access": False, "weekly_off": "sun", "employment_type": "permanent"},
    "factory": {"portal_access": False, "weekly_off": "sun", "employment_type": "permanent",
                "safety_induction_status": "pending", "medical_clearance_status": "pending"},
    "housekeeping": {"portal_access": False, "weekly_off": "sun", "employment_type": "permanent",
                     "safety_induction_status": "pending", "medical_clearance_status": "pending"},
    "pantry": {"portal_access": False, "weekly_off": "sun", "employment_type": "permanent",
               "safety_induction_status": "pending", "medical_clearance_status": "pending"},
    "contract": {"portal_access": False, "weekly_off": "sun",
                 "safety_induction_status": "pending", "medical_clearance_status": "pending", "contractor_verification": "pending"},
    "other": {"portal_access": False, "weekly_off": "sun", "employment_type": "permanent"},
}


def matches(cond: list[dict] | None, ctx: dict) -> bool:
    if cond is None:
        return True
    return any(all(ctx.get(k) in vals for k, vals in clause.items()) for clause in cond)


def context(profile, has_login: bool) -> dict:
    return {
        "worker_type": profile.worker_type or "office", "employment_type": profile.employment_type,
        "employment_status": profile.employment_status, "portal_access": bool(profile.portal_access),
        "probation_status": profile.probation_status or "not_applicable",
        "safety_induction_status": profile.safety_induction_status, "medical_clearance_status": profile.medical_clearance_status,
        "has_login": has_login,
        "pf_applicable": profile.pf_applicable is True, "esic_applicable": profile.esic_applicable is True,
    }


def _blank(v) -> bool:
    return v is None or v is False or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v)


def _value(profile, key: str, user=None):
    # Account holders keep these two on the User row (single source of truth).
    if user is not None and key in ("date_of_joining", "reporting_manager_id"):
        return getattr(user, key)
    if key == "branch_id":
        # Plant / Site: a site picked instead of a plant fills it too.
        return profile.branch_id or profile.work_site_id
    if key == "reporting_manager_id":
        # A supervisor without a portal login is held as reporting_profile_id only.
        return profile.reporting_manager_id or profile.reporting_profile_id
    if key == "documents":
        return True  # documents are checked by missing_documents
    return getattr(profile, key)


def applies(cond: list[dict] | None, ctx: dict) -> bool:
    """A required/complete condition: None = always, [] = never."""
    return cond is None or (bool(cond) and matches(cond, ctx))


def missing(profile, has_login: bool, level: str, user=None, skip: frozenset[str] = frozenset()) -> list[str]:
    """Labels of fields that are visible, required at `level` ('required' or
    'complete') and empty. `skip` = field keys not checked (the Excel import's
    columns HR fills on the record later)."""
    ctx = context(profile, has_login)
    return [
        f["label"] for f in FIELDS
        if f["key"] not in skip and matches(f["visible"], ctx) and applies(f[level], ctx) and _blank(_value(profile, f["key"], user))
    ]


def required_document_keys(profile, has_login: bool) -> list[str]:
    ctx = context(profile, has_login)
    return [k for k, cond in REQUIRED_DOCUMENTS.items() if matches(cond, ctx)]


def missing_documents(profile, has_login: bool, uploaded: dict[str, str]) -> list[str]:
    """Required documents not yet uploaded AND verified. `uploaded` = document
    type → best verification status of its files (verified > pending > rejected)."""
    out = []
    for k in required_document_keys(profile, has_login):
        state = uploaded.get(k)
        if state != "verified":
            out.append(f"{DOCUMENTS[k]} ({'not uploaded' if state is None else 'awaiting verification' if state == 'pending' else 'rejected'})")
    return out


def pending_checks(profile, has_login: bool) -> list[str]:
    """Statuses that are filled in but still Pending."""
    ctx = context(profile, has_login)
    out = []
    for key in ("safety_induction_status", "medical_clearance_status", "contractor_verification"):
        f = FIELDS_BY_KEY[key]
        val = getattr(profile, key)
        if matches(f["visible"], ctx) and val == "pending":
            out.append(f"{f['label']} (pending)")
        if key == "contractor_verification" and matches(f["visible"], ctx) and val == "rejected":
            out.append(f"{f['label']} (rejected)")
    return out


def record_status(profile, has_login: bool, user=None, uploaded: dict[str, str] | None = None) -> tuple[str, list[str]]:
    """('draft' | 'incomplete' | 'complete', what is missing)."""
    gaps = (missing(profile, has_login, "required", user) + missing(profile, has_login, "complete", user)
            + pending_checks(profile, has_login) + missing_documents(profile, has_login, uploaded or {}))
    if profile.is_draft:
        return "draft", gaps
    return ("incomplete" if gaps else "complete"), gaps


def age_problem(profile, today: date) -> str | None:
    """Factories Act: under 14 can't be employed; 15–18 needs a medical fitness certificate."""
    dob = profile.date_of_birth
    if not dob or (profile.worker_type or "office") == "office":
        return None
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 14:
        return (f"{profile.full_name or 'This person'} is {age} years old. Children under 14 can't be employed in a factory "
                "(Factories Act s.67, Child Labour Act). Check the date of birth.")
    if age < 18 and not (profile.medical_clearance_status == "cleared" and profile.medical_fitness_date):
        return (f"{profile.full_name or 'This person'} is {age} — an adolescent. They need a certificate of fitness from a "
                "certifying surgeon before shop-floor work (Factories Act s.68–69). Set Medical Clearance to Cleared with its date.")
    return None


def rules_payload(roles: list[dict] | None = None) -> dict:
    """Everything the form needs, for GET /hr/employees/form-rules."""
    return {
        "sections": SECTIONS,
        "fields": FIELDS,
        "worker_types": WORKER_TYPES,   # full list: an older record's value still shows
        "form_worker_types": FORM_WORKER_TYPES,   # what a new choice may be
        "employment_types": FORM_EMPLOYMENT_TYPES,
        "employment_statuses": list(EMPLOYMENT_STATUSES),
        "probation_statuses": PROBATION_STATUSES,
        "clearance_statuses": CLEARANCE_STATUSES,
        "verification_statuses": VERIFICATION_STATUSES,
        "emergency_relations": list(EMERGENCY_RELATIONS),
        "attendance_policies": ATTENDANCE_POLICIES,
        "documents": DOCUMENTS,
        "document_help": DOCUMENT_HELP,
        "sensitive_documents": sorted(SENSITIVE_DOCUMENTS),
        "required_documents": REQUIRED_DOCUMENTS,
        "defaults": DEFAULTS,
        "roles": roles or [],
    }
