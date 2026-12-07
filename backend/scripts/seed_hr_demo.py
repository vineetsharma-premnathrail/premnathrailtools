"""HR demo data for the LOCAL database: employees and the last three months of
attendance, through the real HR APIs.

Run from backend/:
    venv/Scripts/python.exe scripts/seed_hr_demo.py              # snapshot the DB, then seed
    venv/Scripts/python.exe scripts/seed_hr_demo.py --dry-run    # run everything, roll it all back
    venv/Scripts/python.exe scripts/seed_hr_demo.py --restore    # put the DB back (scripts/seed_demo.py --restore)

What it makes (everything is labelled DEMO):

* Masters: grades, designations, two extra shifts (second, night), punch
  locations with map positions (plants + a deployment site), the 2026
  holiday calendar, Paid Leave balances.
* Employees: a full HR record for every existing demo.* account, 14 more demo
  accounts (workmen and staff, Unit 1 / Unit 2 / RDC, two joined inside the
  window), and 6 people without a portal login (contract labour, housekeeping,
  pantry, security). Each person gets different personal, statutory, family
  and attendance details.
* Documents: 3 to 7 document records per person (Aadhaar, PAN, appointment
  letter, education, previous employment and so on), verified, pending or
  rejected. Records only: no file is stored and nothing goes to SharePoint
  (owner, 2026-12-05).
* Biometric: three eSSL machines talk to the real /iclock receiver. Two are
  approved by HR and push one ATTLOG batch per day for the whole window; the
  third is a new machine still waiting for approval.
* Phone (GPS) punches: RDC staff punch inside the RDC radius (verified). Field
  staff punch at customer sites outside every location, so the reporting
  manager approves or rejects them; the last few stay pending.
* Attendance follows from the punches. Each person has their own punctuality,
  overtime habit, absence rate and missed-punch rate. Also: WFH and on-duty
  days, absences HR marked, regularizations (approved, rejected, pending).
* Leave: Paid Leave only. Approved, rejected, cancelled, pending past and
  pending upcoming, with some half days.
* Lifecycle, travel, assets and visitors come from scripts/demo/seed_hr.py
  where its steps still match the API. A step that fails is reported and skipped.

Local only: refuses to run when DATABASE_URL isn't localhost. Mail, Teams and
SharePoint are stubbed and outbound HTTP is blocked (scripts/demo/_common.py).
Demo people are demo.*@example.invalid and cannot sign in.
"""
from __future__ import annotations

import argparse
import random
import re
import sys
import time as _time
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from demo._common import LABEL, Demo, guard_local_database  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
WINDOW_DAYS = 92
RNG_SEED = 20261205

# ── Places ────────────────────────────────────────────────────────────────
# Punch locations (HR › Masters › Punch Locations). Positions are demo values.
LOCATIONS = [  # key, name, branch key, lat, lng, radius
    ("unit1", f"{LABEL} Unit 1 - Main gate", "unit1", 28.3962410, 77.3127650, 250),
    ("unit2", f"{LABEL} Unit 2 - Main gate", "unit2", 28.4087320, 77.3032180, 200),
    ("rdc", f"{LABEL} RDC - Office block", "rdc", 28.4512870, 77.2968410, 150),
    ("site_tkd", f"{LABEL} Site - Tughlakabad diesel shed", None, 28.5076540, 77.2985210, 300),
]
# Places field staff punch from: outside every location, so the manager decides.
FIELD_SITES = [  # name, lat, lng, why
    ("Northern Railway, Charbagh (Lucknow)", 26.8317410, 80.9196350, "RRV commissioning and trial run at Charbagh yard"),
    ("RDSO, Manak Nagar (Lucknow)", 26.8091240, 80.9168720, "Prototype inspection meeting at RDSO"),
    ("Central Railway, Matunga workshop (Mumbai)", 19.0271230, 72.8553110, "Pre-bid site visit, Matunga workshop tender"),
    ("DMRC, Mundka depot (Delhi)", 28.6826310, 77.0306420, "Track machine demonstration for DMRC"),
    ("Vendor works, Okhla Phase 2 (Delhi)", 28.5354870, 77.2750140, "Vendor inspection of hydraulic power packs"),
    ("West Central Railway, Jabalpur", 23.1645120, 79.9500360, "Breakdown attendance on a tower wagon"),
    ("L&T Metro, Uppal depot (Hyderabad)", 17.4065230, 78.5591470, "Design review with the customer"),
]

# ── Holidays (2026, all plants) ───────────────────────────────────────────
HOLIDAYS = [
    ("2026-01-26", "Republic Day", "national"), ("2026-03-04", "Holi", "festival"),
    ("2026-08-15", "Independence Day", "national"), ("2026-08-28", "Raksha Bandhan", "festival"),
    ("2026-09-04", "Janmashtami", "restricted"), ("2026-10-02", "Gandhi Jayanti", "national"),
    ("2026-10-20", "Dussehra", "festival"), ("2026-10-29", "Karva Chauth", "optional"),
    ("2026-11-08", "Diwali", "festival"), ("2026-11-09", "Govardhan Puja", "festival"),
    ("2026-11-11", "Bhai Dooj", "restricted"), ("2026-11-24", "Guru Nanak Jayanti", "restricted"),
    ("2026-12-25", "Christmas", "national"),
]

GRADES = [
    ("DEMO-L1", f"{LABEL} L1 - Leadership", 90), ("DEMO-M2", f"{LABEL} M2 - Manager / Head", 70),
    ("DEMO-E3", f"{LABEL} E3 - Engineer / Executive", 50), ("DEMO-S4", f"{LABEL} S4 - Supervisor / Staff", 30),
    ("DEMO-W5", f"{LABEL} W5 - Workman", 10),
]
EXTRA_SHIFTS = [  # code, name, start, end, grace, hours
    ("DEMO-B", f"{LABEL} Second shift", time(14, 0), time(22, 30), 10, 8),
    ("DEMO-N", f"{LABEL} Night shift", time(22, 0), time(6, 30), 15, 8),
]

# ── People ────────────────────────────────────────────────────────────────
# Existing demo accounts (scripts/demo/seed_foundation.py), key -> slug.
EXISTING = {
    "partner": "partner", "director": "director", "bd_head": "bd.head", "bd": "bd.exec", "rnd_head": "rnd.head",
    "rnd_engineer": "rnd.engineer", "design_head": "design.manager", "design_engineer": "design.engineer",
    "electrical_head": "electrical.head", "hydraulic_head": "hydraulic.head", "store_manager": "store.manager",
    "store_keeper": "store.keeper", "buyer": "buyer", "purchase_manager": "purchase.manager",
    "production_manager": "production.manager", "production_supervisor": "production.supervisor",
    "quality_manager": "quality.manager", "quality_inspector": "quality.inspector", "project_manager": "project.manager",
    "service_head": "service.head", "service_engineer": "service.engineer", "maintenance_engineer": "maintenance.engineer",
    "hr_manager": "hr.manager", "employee": "employee", "accounts_manager": "accounts.manager", "accountant": "accountant",
}
DEPT_OF = {  # department for accounts whose User row has none
    "rnd_head": "R&D", "rnd_engineer": "R&D", "partner": "HR & Admin", "director": "HR & Admin",
}
# New demo accounts: key, slug, name, designation, department, plant, manager key, worker type, shift, joined
NEW_PEOPLE = [
    ("ramesh", "wm.ramesh", "Ramesh Kumar", "Fitter - Assembly", "Production", "unit1", "production_supervisor", "factory", "GEN", "2015-06-01"),
    ("suresh", "wm.suresh", "Suresh Yadav", "Welder - Fabrication", "Production", "unit1", "production_supervisor", "factory", "DEMO-B", "2018-02-12"),
    ("irfan", "wm.irfan", "Mohd Irfan", "CNC Operator", "Production", "unit2", "production_manager", "factory", "DEMO-N", "2019-09-16"),
    ("deepak", "wm.deepak", "Deepak Sharma", "Electrician - Plant", "Maintenance", "unit1", "maintenance_engineer", "factory", "GEN", "2017-04-03"),
    ("sunita", "wm.sunita", "Sunita Devi", "Quality Assistant", "Quality", "unit1", "quality_manager", "factory", "GEN", "2020-08-10"),
    ("rajesh", "wm.rajesh", "Rajesh Gupta", "Machinist - Lathe", "Production", "unit2", "production_manager", "factory", "DEMO-B", "2014-11-24"),
    ("anil", "wm.anil", "Anil Chauhan", "Painter", "Production", "unit2", "production_manager", "factory", "GEN", "2021-01-18"),
    ("vikas", "wm.vikas", "Vikas Tomar", "Forklift Operator", "Store & Dispatch", "unit1", "store_manager", "factory", "GEN", "2022-03-07"),
    ("manoj", "wm.manoj", "Manoj Paswan", "Helper - Assembly", "Production", "unit1", "production_supervisor", "factory", "GEN", "2026-11-02"),
    ("harish", "wm.harish", "Harish Rawat", "Driver", "HR & Admin", "unit1", "hr_manager", "other", "GEN", "2016-07-11"),
    ("pooja", "st.pooja", "Pooja Malhotra", "Executive - HR & Admin", "HR & Admin", "unit1", "hr_manager", "office", "GEN", "2026-10-12"),
    ("neha", "st.neha", "Neha Arora", "Executive - Accounts", "Accounts", "unit1", "accounts_manager", "office", "GEN", "2023-05-15"),
    ("amit", "st.amit", "Amit Verma", "Design Draughtsman", "Design", "rdc", "design_head", "office", "GEN", "2022-09-05"),
    ("karan", "st.karan", "Karan Singh", "Service Technician", "Service & Commissioning", "unit1", "service_head", "office", "GEN", "2021-06-21"),
]
# People without a portal login (HR › Employees › Add Employee): first, last, worker type, other text,
# designation, department, plant/site, manager key, fixed term? (Contract labour is no longer a category, 2026-12-04.)
NO_LOGIN = [
    ("Ram", "Prasad", "factory", None, "Helper - Fabrication", "Production", "unit1", "production_supervisor", False),
    ("Shyam", "Lal", "factory", None, "Rigger", "Production", "site_tkd", "service_head", True),
    ("Bablu", "Kumar", "factory", None, "Helper - Loading", "Store & Dispatch", "unit1", "store_manager", True),
    ("Geeta", "Devi", "housekeeping", None, "Housekeeping Attendant", "HR & Admin", "unit1", "hr_manager", False),
    ("Raju", "Thapa", "pantry", None, "Pantry Boy", "HR & Admin", "unit1", "hr_manager", False),
    ("Balwant", "Singh", "other", "Security guard", "Security Guard", "HR & Admin", "unit1", "hr_manager", False),
]
# Real-looking names for the existing role accounts' family / personal details.
GIVEN = {
    "partner": ("Rajiv", "Mehta", "M"), "director": ("Sanjay", "Bansal", "M"), "bd_head": ("Vivek", "Khanna", "M"),
    "bd": ("Ritu", "Saxena", "F"), "rnd_head": ("Alok", "Tiwari", "M"), "rnd_engineer": ("Rohit", "Jain", "M"),
    "design_head": ("Prakash", "Rao", "M"), "design_engineer": ("Kavita", "Negi", "F"), "electrical_head": ("Mahesh", "Pandey", "M"),
    "hydraulic_head": ("Dinesh", "Bhatia", "M"), "store_manager": ("Naresh", "Kapoor", "M"), "store_keeper": ("Sachin", "Rana", "M"),
    "buyer": ("Shalini", "Goyal", "F"), "purchase_manager": ("Ashok", "Aggarwal", "M"), "production_manager": ("Rakesh", "Dagar", "M"),
    "production_supervisor": ("Jitender", "Bhati", "M"), "quality_manager": ("Sunil", "Mishra", "M"), "quality_inspector": ("Gaurav", "Joshi", "M"),
    "project_manager": ("Anjali", "Sethi", "F"), "service_head": ("Manish", "Dubey", "M"), "service_engineer": ("Arvind", "Yadav", "M"),
    "maintenance_engineer": ("Yogesh", "Kaushik", "M"), "hr_manager": ("Meenakshi", "Chawla", "F"), "employee": ("Pawan", "Kumar", "M"),
    "accounts_manager": ("Vinod", "Garg", "M"), "accountant": ("Priya", "Sharma", "F"),
}
FATHERS = ["Ram Kishan", "Om Prakash", "Satish Chand", "Mahender Singh", "Krishan Lal", "Hari Om", "Jagdish Prasad", "Shiv Kumar",
           "Rajendra Prasad", "Mohan Lal", "Brij Mohan", "Suresh Chand", "Abdul Rashid", "Devender Singh", "Ramesh Chand"]
SPOUSES_M = ["Sunita", "Rekha", "Pooja", "Neelam", "Anita", "Shabnam", "Kiran", "Meena", "Seema", "Rachna"]
SPOUSES_F = ["Rahul", "Amit", "Sandeep", "Vikram", "Naveen", "Ajay", "Manoj", "Tarun"]
CHILDREN = ["Aarav", "Diya", "Kabir", "Ananya", "Vihaan", "Ishita", "Arjun", "Saanvi", "Reyansh", "Myra"]
AREAS = [("Sector 15", "Faridabad", "121007"), ("Sector 28", "Faridabad", "121008"), ("NIT 3", "Faridabad", "121001"),
         ("Ballabgarh", "Faridabad", "121004"), ("Old Faridabad", "Faridabad", "121002"), ("Sector 21C", "Faridabad", "121001"),
         ("Palwal Road", "Palwal", "121102"), ("Badarpur", "New Delhi", "110044"), ("Sarita Vihar", "New Delhi", "110076"),
         ("Tigaon", "Faridabad", "121101"), ("Sector 46", "Gurugram", "122003"), ("Sohna Road", "Gurugram", "122018")]
NATIVE = [("Etawah", "Uttar Pradesh", "206001"), ("Darbhanga", "Bihar", "846004"), ("Almora", "Uttarakhand", "263601"),
          ("Rewari", "Haryana", "123401"), ("Aligarh", "Uttar Pradesh", "202001"), ("Bharatpur", "Rajasthan", "321001"),
          ("Gorakhpur", "Uttar Pradesh", "273001"), ("Hisar", "Haryana", "125001")]
BLOOD = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
PAST_EMPLOYERS = ["DEMO Escorts Kubota Ltd", "DEMO JCB India Ltd", "DEMO Whirlpool of India", "DEMO Lakhani Rubber Works",
                  "DEMO Sona Comstar", "DEMO Indo Farm Equipment", "DEMO Jindal Rail Infra"]
LEAVE_REASONS = ["Family function at native place", "Fever, doctor advised rest", "Child's school admission",
                 "Marriage of cousin in Rewari", "Personal work at bank and tehsil", "Mother's medical check-up at AIIMS",
                 "Festival travel to home town", "House shifting", "Vehicle registration at RTO",
                 "Dental treatment", "Attending a relative's funeral", "Wife's delivery, hospital visits"]


# ── Small helpers ─────────────────────────────────────────────────────────

def aadhaar(rng: random.Random) -> str:
    from app.modules.hr.schemas.employee_profile import aadhaar_checksum_ok
    while True:
        body = str(rng.randint(2, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(10))
        for d in "0123456789":
            if aadhaar_checksum_ok(body + d):
                return body + d


def pan(rng: random.Random, last: str) -> str:
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    return ("".join(rng.choice(letters) for _ in range(3)) + "P" + last[0].upper()
            + f"{rng.randint(1000, 9999)}" + rng.choice(letters))


def phone(rng: random.Random) -> str:
    return f"+91 {rng.choice('6789')}{rng.randint(1000, 9999)} {rng.randint(10000, 99999)}"


def ist(d: date, t: time) -> datetime:
    return datetime.combine(d, t).replace(tzinfo=IST)


def jitter(lat: float, lng: float, rng: random.Random, max_m: float) -> tuple[float, float]:
    import math
    r = rng.uniform(5, max_m)
    a = rng.uniform(0, 2 * math.pi)
    return lat + (r * math.cos(a)) / 111_320, lng + (r * math.sin(a)) / (111_320 * math.cos(math.radians(lat)))


class Ctx:
    """What the steps share."""

    def __init__(self, demo: Demo):
        self.demo = demo
        self.db = demo.db
        self.rng = random.Random(RNG_SEED)
        self.today = demo.today
        self.start = self.today - timedelta(days=WINDOW_DAYS)
        self.people: dict = {}          # key -> User
        self.spec: dict = {}            # key -> dict of person traits
        self.branches: dict = {}        # unit1/unit2/rdc -> id
        self.depts: dict = {}           # name -> id
        self.grades: dict = {}
        self.shifts: dict = {}          # code -> id (GEN, DEMO-B, DEMO-N)
        self.designations: dict = {}    # designation text -> id
        self.locations: dict = {}       # key -> HrWorkSite id
        self.paid_leave_id = None
        self.workers: list = []         # no-login profile dicts
        self._dept_cache: dict = {}

    def note(self, text: str) -> None:
        self.demo.note("hr", text)

    def call(self, method, url, user=None, **kw):
        return self.demo.call(method, url, user, **kw)

    def try_call(self, method, url, user=None, **kw):
        return self.demo.try_call(method, url, user, **kw)

    def dept(self, name: str, plant: str) -> int:
        """The department of that name under the plant (Add Employee's "+ Add department" returns it or adds it)."""
        key = (name, plant)
        if key not in self._dept_cache:
            self._dept_cache[key] = self.call("POST", "/hr/masters/departments", json={"name": name, "branch_id": self.branches[plant]})["id"]
        return self._dept_cache[key]

    def mgr_of(self, u):
        from app.modules.main.models.user import User
        return self.db.get(User, u.reporting_manager_id) if u.reporting_manager_id else None

    def decide(self, url: str, approver, body: dict):
        """Decide as `approver`; if the engine says another person decides, act as that person."""
        from app.modules.main.models.user import User
        status, resp = self.try_call("POST", url, approver, json=body)
        if status == 403 and isinstance(resp, dict):
            m = re.search(r"waiting for (.+?) at stage", str(resp.get("detail", "")))
            who = m and self.db.query(User).filter(User.name == m.group(1)).first()
            if who:
                status, resp = self.try_call("POST", url, who, json=body)
        return status, resp


# ── Step 1: masters ───────────────────────────────────────────────────────

def step_masters(c: Ctx) -> None:
    from app.modules.organization.models.branch import Branch
    from app.modules.organization.models.department import Department

    for b in c.db.query(Branch).all():
        key = {"unit 1": "unit1", "unit 2": "unit2", "rdc": "rdc"}.get(b.name.strip().lower())
        if key:
            c.branches[key] = b.id
    missing = {"unit1", "unit2", "rdc"} - set(c.branches)
    if missing:
        raise SystemExit(f"Plants {', '.join(sorted(missing))} not found (expected Unit 1, Unit 2, RDC in Organization › Plants).")
    for d in c.db.query(Department).order_by(Department.id).all():
        c.depts.setdefault(d.name, d.id)

    c.grades = {g["code"]: g["id"] for g in c.call("GET", "/hr/masters/grades")}
    for code, name, level in GRADES:
        if code not in c.grades:
            c.grades[code] = c.call("POST", "/hr/masters/grades", json={
                "code": code, "name": name, "level": level, "description": f"{LABEL} grade band (pay is in ADP)."})["id"]

    shifts = c.call("GET", "/hr/masters/shifts")
    by_code = {s["code"]: s for s in shifts}
    gen = by_code.get("GEN") or next((s for s in shifts if not s.get("is_night")), None)
    if gen is None:
        gen = c.call("POST", "/hr/masters/shifts", json={"code": "GEN", "name": "General shift", "start_time": "09:00",
                                                         "end_time": "17:30", "grace_minutes": 10, "working_hours": 8})
    c.shifts["GEN"] = gen["id"]
    c.gen_start = time.fromisoformat(gen["start_time"][:5])
    c.gen_end = time.fromisoformat(gen["end_time"][:5])
    for code, name, start, end, grace, hours in EXTRA_SHIFTS:
        if code not in by_code:
            by_code[code] = c.call("POST", "/hr/masters/shifts", json={
                "code": code, "name": name, "start_time": start.isoformat(), "end_time": end.isoformat(),
                "grace_minutes": grace, "working_hours": hours})
        c.shifts[code] = by_code[code]["id"]

    sites = {(s["name"] or "").lower(): s for s in c.call("GET", "/hr/masters/punch-locations")}
    for key, name, bkey, lat, lng, radius in LOCATIONS:
        s = sites.get(name.lower())
        if s is None:
            s = c.call("POST", "/hr/masters/punch-locations", json={
                "name": name, "branch_id": c.branches.get(bkey) if bkey else None, "latitude": lat, "longitude": lng, "radius_m": radius})
        c.locations[key] = s["id"]

    res = c.call("POST", "/hr/holidays/bulk", json={"rows": [
        {"holiday_date": d, "name": f"{LABEL} {n}", "holiday_type": t, "description": f"{LABEL} holiday calendar 2026"}
        for d, n, t in HOLIDAYS]})
    lt = {t["code"]: t for t in c.call("GET", "/hr/leave/types")}
    if "PL" not in lt:
        raise SystemExit("Leave type PL (Paid Leave) not found. Open HR › Leave once (the app creates it) and run again.")
    c.paid_leave_id = lt["PL"]["id"]
    c.note(f"masters: {len(GRADES)} grades, shifts GEN/second/night, {len(LOCATIONS)} punch locations, "
           f"holidays {len(res['created'])} added / {len(res['skipped'])} already there")


# ── Step 2: people & employee records ─────────────────────────────────────

def _traits(c: Ctx, key: str, u, worker_type: str, shift: str, plant: str, joined: date) -> dict:
    """Per-person habits: every employee behaves differently."""
    r = random.Random(f"{RNG_SEED}-{key}")
    geo_rdc = plant == "rdc"
    field = key in ("service_engineer", "service_head", "karan", "bd", "bd_head", "project_manager")
    exempt = key in ("partner", "director")
    return {
        "key": key, "worker_type": worker_type, "shift": shift, "plant": plant, "joined": joined,
        "policy": "exempt" if exempt else ("self" if (geo_rdc or field) else "biometric"),
        "phone": geo_rdc or field, "field": field,
        "field_rate": {"service_engineer": 0.42, "karan": 0.38, "service_head": 0.22, "bd": 0.3, "bd_head": 0.18,
                       "project_manager": 0.15}.get(key, 0.0),
        "late_mean": r.choice([-18, -12, -8, -5, -2, 0, 3, 6, 9, 14]),
        "late_sd": r.uniform(3, 11),
        "ot_mean": r.choice([0, 5, 10, 20, 35, 60, 90]) if worker_type in ("factory", "other") else r.choice([0, 10, 25, 45]),
        "absent_rate": r.choice([0.0, 0.005, 0.01, 0.02, 0.03, 0.05]),
        "miss_out_rate": r.choice([0.0, 0.01, 0.02, 0.035]),
        "dup_rate": r.choice([0.0, 0.02, 0.05]),
        "wfh_rate": r.choice([0.0, 0.02, 0.04]) if worker_type == "office" and not field else 0.0,
        "weekly_off": "sat,sun" if (worker_type == "office" and plant == "rdc") or key in ("accounts_manager", "accountant", "neha") else "sun",
        "leaves": r.randint(1, 4) if not exempt else 0,
    }


def step_people(c: Ctx) -> None:
    from app.modules.main.models.user import User

    for key, slug in EXISTING.items():
        u = c.db.query(User).filter(User.email == f"demo.{slug}@example.invalid").first()
        if u is not None:
            c.people[key] = u
    if "hr_manager" not in c.people or "partner" not in c.people:
        raise SystemExit("The base demo people are missing. Run scripts/seed_demo.py --just foundation first.")

    for key, slug, name, desig, dept, plant, mgr, *_ in NEW_PEOPLE:
        u = c.demo.user(slug, name, ["hr"], designation=desig, department=dept)
        u.branch_id = c.branches[plant]
        u.reporting_manager_id = c.people[mgr].id
        c.db.commit()
        c.people[key] = u
        c.people[key] = c.demo.assign(u, "Employee self-service")
    c.note(f"{len(c.people)} demo accounts ({len(NEW_PEOPLE)} new workmen / staff)")


def _designation(c: Ctx, text: str, dept_id, grade_code: str) -> int:
    if text in c.designations:
        return c.designations[text]
    if not c.designations:
        c.designations.update({d["name"]: d["id"] for d in c.call("GET", "/hr/masters/designations")})
        if text in c.designations:
            return c.designations[text]
    code = f"DEMO-{len([k for k in c.designations]) + 1:03d}"
    while True:
        st, body = c.try_call("POST", "/hr/masters/designations", json={
            "code": code, "name": text, "grade_id": c.grades[grade_code], "department_id": dept_id})
        if st < 400:
            c.designations[text] = body["id"]
            return body["id"]
        if st == 409 or "already" in str(body):
            code = f"DEMO-{c.rng.randint(100, 999)}"
            continue
        raise SystemExit(f"Designation '{text}' could not be created ({st}): {body}")


def _grade_for(key: str, desig: str, worker_type: str) -> str:
    if key in ("partner", "director"):
        return "DEMO-L1"
    if "Head" in desig or "Manager" in desig:
        return "DEMO-M2"
    if worker_type == "factory" or key in ("harish",):
        return "DEMO-W5"
    if "Supervisor" in desig or "Keeper" in desig or "Technician" in desig:
        return "DEMO-S4"
    return "DEMO-E3"


def _family(r: random.Random, gender: str, married: bool, last: str, dob: date) -> list:
    out = [{"relation": "father", "name": f"{r.choice(FATHERS)} {last}", "mobile": phone(r)}]
    if married:
        sp = r.choice(SPOUSES_M if gender == "male" else SPOUSES_F)
        out.append({"relation": "spouse", "name": f"{sp} {last}", "mobile": phone(r),
                    "date_of_birth": (dob + timedelta(days=r.randint(-900, 1500))).isoformat()})
        for _ in range(r.randint(0, 2)):
            out.append({"relation": r.choice(["son", "daughter"]), "name": f"{r.choice(CHILDREN)} {last}",
                        "date_of_birth": date(r.randint(2010, 2023), r.randint(1, 12), r.randint(1, 28)).isoformat()})
    else:
        out.append({"relation": "mother", "name": f"{r.choice(['Kamla', 'Savitri', 'Usha', 'Shanti', 'Pushpa'])} Devi", "mobile": phone(r)})
    return out


def _personal(c: Ctx, key: str, first: str, last: str, gender: str, n: int, joined: date, worker_type: str) -> dict:
    r = random.Random(f"{RNG_SEED}-pii-{key}")
    age = r.randint(22, 52) if key not in ("partner", "director") else r.randint(52, 60)
    dob = date(c.today.year - age, r.randint(1, 12), r.randint(1, 28))
    married = age > 27 and r.random() < 0.8
    area, city, pin = r.choice(AREAS)
    house = f"House {r.randint(12, 980)}, {area}, {city}, {'Haryana' if city in ('Faridabad', 'Palwal', 'Gurugram') else 'Delhi'} {pin}"
    if r.random() < 0.45:
        town, state, npin = r.choice(NATIVE)
        permanent = f"Village/Mohalla {r.randint(1, 40)}, {town}, {state} {npin}"
    else:
        permanent = house
    family = _family(r, gender, married, last, dob)
    em = family[1] if married else family[0]
    factoryish = worker_type in ("factory", "contract", "housekeeping", "pantry", "other")
    out = {
        "gender": gender, "date_of_birth": dob.isoformat(), "father_name": family[0]["name"],
        "blood_group": r.choice(BLOOD), "marital_status": "married" if married else "single",
        "personal_phone": phone(r), "personal_email": f"{first.lower()}.{last.lower()}{r.randint(1, 99)}@example.invalid",
        "emergency_contact_name": em["name"], "emergency_contact_phone": em.get("mobile") or phone(r),
        "emergency_contact_relation": "Spouse" if married else "Father",
        "current_address": house, "permanent_address": permanent,
        "pan_number": pan(r, last), "aadhaar_number": aadhaar(r),
        "uan_number": f"10{r.randint(10**9, 10**10 - 1)}",
        "family_members": family,
    }
    if factoryish:
        out["esic_number"] = f"{r.randint(10**9, 10**10 - 1)}"[:10]
    return out


def _work_payload(c: Ctx, key: str, t: dict, desig: str, dept: str, n: int) -> dict:
    grade = _grade_for(key, desig, t["worker_type"])
    dept_id = c.dept(dept, t["plant"])
    r = random.Random(f"{RNG_SEED}-work-{key}")
    joined: date = t["joined"]
    on_probation = (c.today - joined).days < 180
    p = {
        "employee_code": f"DEMO-{1000 + n}",
        "department_id": dept_id, "designation_id": _designation(c, f"{LABEL} {desig}", dept_id, grade),
        "grade_id": c.grades[grade], "branch_id": c.branches[t["plant"]], "shift_id": c.shifts[t["shift"]],
        "date_of_joining": joined.isoformat(), "employment_type": "trainee" if key == "manoj" else "permanent",
        "employment_status": "active", "worker_type": t["worker_type"],
        "probation_status": "on_probation" if on_probation else "confirmed",
        "attendance_policy": t["policy"], "weekly_off": t["weekly_off"],
        "work_location": {"unit1": "Faridabad - Unit 1", "unit2": "Faridabad - Unit 2", "rdc": "Faridabad - RDC"}[t["plant"]],
        "notes": f"{LABEL} employee record.",
    }
    if t["worker_type"] == "other":
        p["worker_type_other"] = "Driver"
    if on_probation:
        p["probation_end_date"] = (joined + timedelta(days=182)).isoformat()
    else:
        p["confirmation_date"] = (joined + timedelta(days=182)).isoformat()
    if t["policy"] == "biometric":
        p["biometric_code"] = f"{1000 + n}"
    if t["worker_type"] in ("factory", "other"):
        p["safety_induction_status"] = "completed"
        p["safety_induction_date"] = (joined + timedelta(days=r.randint(0, 3))).isoformat()
        p["medical_clearance_status"] = r.choice(["cleared", "cleared", "cleared", "pending"])
        if p["medical_clearance_status"] == "cleared":
            p["medical_fitness_date"] = (joined - timedelta(days=r.randint(2, 20))).isoformat()
        p["ot_eligible"] = True
    return p


def step_employees(c: Ctx) -> None:
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    new = {row[0]: row for row in NEW_PEOPLE}
    done = 0
    for n, (key, u) in enumerate(c.people.items(), 1):
        r = random.Random(f"{RNG_SEED}-join-{key}")
        if key in new:
            _k, _s, name, desig, dept, plant, _m, wt, shift, joined = new[key]
            first, last = name.split(" ", 1)
            gender = "female" if first in ("Sunita", "Pooja", "Neha") else "male"
            joined = date.fromisoformat(joined)
        else:
            first, last, g = GIVEN.get(key, ("Demo", "Person", "M"))
            gender = "female" if g == "F" else "male"
            desig = u.designation or key.replace("_", " ").title()
            dept = u.department if u.department and u.department != LABEL else DEPT_OF.get(key, "HR & Admin")
            plant = next((k for k, v in c.branches.items() if v == u.branch_id), "unit1")
            wt = "factory" if key in ("employee", "production_supervisor", "store_keeper") else "office"
            shift = "DEMO-B" if key == "production_supervisor" else "GEN"
            joined = date(r.randint(2005, 2024), r.randint(1, 12), r.randint(1, 28))
            if key == "store_keeper":
                joined = date(2026, 7, 6)
        t = _traits(c, key, u, wt, shift, plant, joined)
        t.update(first=first, last=last, gender=gender, desig=desig, dept=dept, n=n)
        c.spec[key] = t
        if u.id == c.demo.me.id:
            continue
        existing = c.db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == u.id).first()
        if existing is not None and (existing.notes or "").startswith(LABEL) and existing.employee_code:
            continue
        if existing is None:
            # Since 2026-12-04 the API never links a new HR record to a portal account, but attendance,
            # leave and punches still need that link: create the linked row (like the older linked
            # records the app keeps editable), then send every field through the API below.
            c.db.add(HrEmployeeProfile(user_id=u.id, notes=f"{LABEL} employee record.", created_by_id=c.demo.me.id))
            c.db.commit()
        payload = {**_work_payload(c, key, t, desig, dept, n), **_personal(c, key, first, last, gender, n, joined, wt)}
        if u.reporting_manager_id:
            payload["reporting_manager_id"] = u.reporting_manager_id
        c.call("PATCH", f"/hr/employees/{u.id}", json=payload)
        done += 1
    c.db.expire_all()
    c.note(f"employee records: {done} written ({len(c.people)} demo accounts in all; two joined inside the window)")


def step_workers(c: Ctx) -> None:
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    for i, (first, last, wt, other, desig, dept, place, mgr, fixed_term) in enumerate(NO_LOGIN, 1):
        code = f"DEMO-W{200 + i}"
        row = c.db.query(HrEmployeeProfile).filter(HrEmployeeProfile.employee_code == code).first()
        if row is not None:
            c.workers.append({"id": row.id, "name": row.full_name, "type": wt})
            continue
        key = f"worker{i}"
        r = random.Random(f"{RNG_SEED}-{key}")
        joined = date(r.randint(2019, 2026), r.randint(1, 10), r.randint(1, 28))
        plant = place if place in c.branches else "unit1"
        dept_id = c.dept(dept, plant)
        payload = {
            "first_name": first, "last_name": last, "employee_code": code, "worker_type": wt,
            "department_id": dept_id, "designation_id": _designation(c, f"{LABEL} {desig}", dept_id, "DEMO-W5"),
            "grade_id": c.grades["DEMO-W5"], "branch_id": c.branches[plant], "shift_id": c.shifts["GEN"],
            "date_of_joining": joined.isoformat(), "employment_type": "fixed_term" if fixed_term else "permanent",
            "employment_status": "active", "probation_status": "not_applicable",
            "reporting_manager_id": c.people[mgr].id, "attendance_policy": "supervisor", "weekly_off": "sun",
            "safety_induction_status": "completed", "safety_induction_date": joined.isoformat(),
            "medical_clearance_status": "cleared", "medical_fitness_date": (joined - timedelta(days=5)).isoformat(),
            "work_location": "Tughlakabad diesel shed (deployed)" if place == "site_tkd" else "Faridabad - Unit 1",
            "notes": f"{LABEL} worker without a portal login.",
            **_personal(c, key, first, last, "female" if first == "Geeta" else "male", 200 + i, joined, wt),
        }
        if other:
            payload["worker_type_other"] = other
        if place == "site_tkd":
            payload["work_site_id"] = c.locations["site_tkd"]
        if fixed_term:
            payload.update({"contract_start_date": "2026-04-01", "contract_end_date": "2027-03-31"})
        payload.pop("uan_number", None) if wt in ("housekeeping", "pantry") else None
        w = c.call("POST", "/hr/employees/workers", json=payload)
        c.workers.append({"id": w["profile_id"], "name": w.get("name") or f"{first} {last}", "type": wt})
    c.note(f"{len(c.workers)} people without a portal login (factory helpers, housekeeping, pantry, security)")


# ── Step 3: documents (records only, no file) ─────────────────────────────

def step_documents(c: Ctx) -> None:
    from app.modules.hr.models.employee_profile import HrEmployeeProfile
    from app.modules.hr.services.workforce_rules import CHECKLIST_DOCUMENT_TYPES, SENSITIVE_DOCUMENTS
    from app.modules.main.models.user_document import UserDocument

    if c.db.query(UserDocument).filter(UserDocument.remarks.like(f"{LABEL}%")).first() is not None:
        c.note("documents already seeded - kept")
        return
    now = datetime.now(timezone.utc)
    owners = [("user", u.id, key) for key, u in c.people.items() if u.id != c.demo.me.id]
    owners += [("profile", w["id"], f"worker-{w['id']}") for w in c.workers]
    n = 0
    for kind, oid, key in owners:
        r = random.Random(f"{RNG_SEED}-docs-{key}")
        prof = (c.db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == oid).first() if kind == "user"
                else c.db.get(HrEmployeeProfile, oid))
        joined = (prof.date_of_joining if prof and prof.date_of_joining else None) or (c.people.get(key).date_of_joining if key in c.people else None) \
            or date(2020, 1, 1)
        picks = ["aadhaar", "pan", "photo"] + r.sample(
            ["appointment_letter", "education", "bank", "address_proof", "resume", "medical", "safety_training",
             "previous_employment", "uan_pf", "police"], r.randint(0, 4))
        for ck in picks:
            status = r.choices(["verified", "pending", "rejected"], weights=[75, 18, 7])[0]
            doc = UserDocument(
                user_id=oid if kind == "user" else None, hr_profile_id=oid if kind == "profile" else (prof.id if prof else None),
                checklist_key=ck, document_type=CHECKLIST_DOCUMENT_TYPES[ck],
                document_name=f"{LABEL} {CHECKLIST_DOCUMENT_TYPES[ck]}",
                document_number=(prof.aadhaar_number[-4:].rjust(12, "X") if ck == "aadhaar" and prof and prof.aadhaar_number
                                 else prof.pan_number if ck == "pan" and prof else None),
                issue_date=joined - timedelta(days=r.randint(30, 3000)) if ck in ("education", "medical", "police", "address_proof") else None,
                expiry_date=c.today + timedelta(days=r.randint(-20, 700)) if ck in ("medical", "police") else None,
                issuing_authority={"aadhaar": "UIDAI", "pan": "Income Tax Department", "police": "Faridabad Police",
                                   "education": r.choice(["CBSE", "HSBTE", "ITI Faridabad", "MDU Rohtak", "YMCA Faridabad"])}.get(ck),
                previous_company=r.choice(PAST_EMPLOYERS) if ck == "previous_employment" else None,
                period_from=date(r.randint(2008, 2016), 4, 1) if ck == "previous_employment" else None,
                period_to=joined - timedelta(days=r.randint(5, 60)) if ck == "previous_employment" else None,
                filename=f"{LABEL}-{ck}.pdf", content_type="application/pdf", size=r.randint(80_000, 1_900_000),
                sharepoint_path=None, sharepoint_url=None,
                confidentiality="hr_only" if ck in SENSITIVE_DOCUMENTS else "internal",
                verification_status=status,
                verified_by_id=c.demo.me.id if status != "pending" else None,
                verified_at=now - timedelta(days=r.randint(1, 80)) if status != "pending" else None,
                remarks=(f"{LABEL} record only - no file stored. "
                         + {"rejected": "Rejected: scan is blurred, please upload a clear copy.", "pending": "Waiting for HR check.",
                            "verified": "Checked against the original."}[status]),
                created_by_id=c.demo.me.id,
            )
            c.db.add(doc)
            n += 1
    c.db.commit()
    c.note(f"documents: {n} records for {len(owners)} people (verified / pending / rejected; no files)")


# ── Step 4: leave ─────────────────────────────────────────────────────────

def _workdays(c: Ctx, key: str, start: date, end: date) -> list[date]:
    from app.modules.hr.services.calendar import CalendarCache
    cache = c.cache if getattr(c, "cache", None) else CalendarCache(c.db)
    c.cache = cache
    ctx = cache.context(c.people[key])
    out = []
    d = start
    while d <= end:
        if cache.day_kind(ctx, d)[0] == "working":
            out.append(d)
        d += timedelta(days=1)
    return out


def step_leave(c: Ctx) -> None:
    from app.modules.hr.models.leave import HrLeaveBalance, HrLeaveRequest

    ids = [u.id for u in c.people.values()]
    year = c.today.year
    for key, u in c.people.items():
        if u.id == c.demo.me.id or c.spec[key]["policy"] == "exempt":
            continue
        if c.db.query(HrLeaveBalance).filter(HrLeaveBalance.user_id == u.id, HrLeaveBalance.leave_type_id == c.paid_leave_id,
                                             HrLeaveBalance.year == year).first():
            continue
        joined = c.spec[key]["joined"]
        days = 18 if joined.year < year else max(2, round(18 * (12 - joined.month) / 12))
        c.call("POST", "/hr/leave/balances/adjust", json={
            "user_id": u.id, "leave_type_id": c.paid_leave_id, "year": year, "delta": days,
            "reason": f"{LABEL} {year} Paid Leave allotment ({days} days)"})
    if c.db.query(HrLeaveRequest).filter(HrLeaveRequest.user_id.in_(ids), HrLeaveRequest.reason.like(f"{LABEL} %")).first():
        c.note("leave requests already seeded - kept")
        return
    c.cache = None
    tally = {"approved": 0, "rejected": 0, "cancelled": 0, "pending": 0, "skipped": 0}
    upcoming_left, past_pending_left = 9, 4
    for key, u in c.people.items():
        t = c.spec[key]
        if u.id == c.demo.me.id or t["policy"] == "exempt" or not u.reporting_manager_id:
            continue
        r = random.Random(f"{RNG_SEED}-leave-{key}")
        lo = max(c.start + timedelta(days=3), t["joined"] + timedelta(days=10))
        pool = _workdays(c, key, lo, c.today - timedelta(days=2))
        plan = []
        for _ in range(t["leaves"]):
            if len(pool) < 5:
                break
            s = r.choice(pool[:-3])
            length = r.choices([1, 1, 2, 3, 4], weights=[40, 15, 25, 15, 5])[0]
            span = [d for d in pool if s <= d][:length]
            plan.append((span[0], span[-1], "past"))
            pool = [d for d in pool if d < span[0] - timedelta(days=3) or d > span[-1] + timedelta(days=3)]
        if past_pending_left and r.random() < 0.25 and pool:
            d = r.choice([x for x in pool if x > c.today - timedelta(days=12)] or pool[-1:])
            plan.append((d, d, "past_pending"))
            past_pending_left -= 1
        if upcoming_left and r.random() < 0.45:
            fut = _workdays(c, key, c.today + timedelta(days=4), date(year, 12, 31))
            if fut:
                s = r.choice(fut[:-2] or fut)
                e = [d for d in fut if d >= s][:r.choice([1, 2, 3])][-1]
                plan.append((s, e, "upcoming"))
                upcoming_left -= 1
        for s, e, kind in plan:
            half = kind == "past" and s == e and r.random() < 0.2
            session = r.choice(["first_half", "second_half"]) if half else "full"
            data = {"leave_type_id": str(c.paid_leave_id), "from_date": s.isoformat(), "to_date": e.isoformat(),
                    "from_session": session, "to_session": session, "reason": f"{LABEL} {r.choice(LEAVE_REASONS)}",
                    "contact_during_leave": phone(r)}
            st, req = c.try_call("POST", "/hr/leave/requests", u, data=data)
            if st >= 400 and half:
                data.update(from_session="full", to_session="full")
                st, req = c.try_call("POST", "/hr/leave/requests", u, data=data)
            if st >= 400:
                tally["skipped"] += 1
                continue
            mgr = c.mgr_of(u)
            if kind != "past":
                tally["pending"] += 1
                if kind == "upcoming" and r.random() < 0.35 and mgr:
                    st2, _ = c.decide(f"/hr/leave/requests/{req['id']}/approve", mgr, {"remarks": "Approved. Hand over pending work."})
                    if st2 < 400:
                        tally["pending"] -= 1
                        tally["approved"] += 1
                continue
            roll = r.random()
            if roll < 0.08:
                c.try_call("POST", f"/hr/leave/requests/{req['id']}/cancel", u, json={"remarks": "Plan changed, not needed now."})
                tally["cancelled"] += 1
            elif roll < 0.2 and mgr:
                st2, _ = c.decide(f"/hr/leave/requests/{req['id']}/reject", mgr, {"remarks": r.choice([
                    "Dispatch week, please take it after the 15th.", "Two people already on leave in the section that day.",
                    "Audit is scheduled that day. Pick another date."])})
                tally["rejected" if st2 < 400 else "pending"] += 1
            elif mgr:
                st2, body = c.decide(f"/hr/leave/requests/{req['id']}/approve", mgr, {"remarks": r.choice(["Approved.", "OK, take care.", "Approved. Inform the shift in-charge."])})
                tally["approved" if st2 < 400 else "pending"] += 1
                if st2 >= 400:
                    c.note(f"leave {req['request_no']} left pending: {str(body)[:200]}")
    c.note("leave (Paid Leave): " + ", ".join(f"{v} {k}" for k, v in tally.items()))


# ── Step 5: biometric machines + punches ──────────────────────────────────

DEVICES = [  # serial, name, plant key
    ("CQZ7232460", f"{LABEL} Unit 1 - Main gate (eSSL MB20)", "unit1"),
    ("CQZ7232461", f"{LABEL} Unit 2 - Main gate (eSSL MB20)", "unit2"),
]
NEW_DEVICE = "CQZ7232462"


def _leave_days(c: Ctx) -> dict:
    """(user_id, date) -> 'full' / 'half' for approved or pending leave."""
    from app.modules.hr.models.leave import HrLeaveRequest
    out = {}
    for lr in c.db.query(HrLeaveRequest).filter(HrLeaveRequest.user_id.in_([u.id for u in c.people.values()]),
                                                HrLeaveRequest.status.in_(("approved", "pending"))).all():
        d = lr.from_date
        while d <= lr.to_date:
            half = lr.from_date == lr.to_date and lr.from_session != "full"
            out[(lr.user_id, d)] = "half" if half else "full"
            d += timedelta(days=1)
    return out


def _day_plan(c: Ctx, key: str, d: date, leave: str | None, r: random.Random) -> dict | None:
    """When this person came and went on day d (None = didn't come)."""
    t = c.spec[key]
    if leave == "full":
        return None
    if r.random() < t["absent_rate"]:
        return {"absent": True}
    if r.random() < t["wfh_rate"]:
        return {"wfh": True}
    code = t["shift"]
    start, end = {"GEN": (c.gen_start, c.gen_end), "DEMO-B": (time(14, 0), time(22, 30)), "DEMO-N": (time(22, 0), time(6, 30))}[code]
    s = ist(d, start)
    e = ist(d + timedelta(days=1) if end <= start else d, end)
    late = max(-35, min(75, r.gauss(t["late_mean"], t["late_sd"])))
    if r.random() < 0.04:
        late += r.randint(20, 55)  # traffic / bus missed
    ot = max(-10, r.gauss(t["ot_mean"], 15)) if r.random() < 0.7 else r.uniform(-8, 12)
    cin = s + timedelta(minutes=late, seconds=r.randint(0, 59))
    cout = e + timedelta(minutes=ot, seconds=r.randint(0, 59))
    if leave == "half":
        if r.random() < 0.5:
            cin = s + (e - s) / 2 + timedelta(minutes=r.randint(-10, 20))
        else:
            cout = s + (e - s) / 2 + timedelta(minutes=r.randint(-15, 10))
    if r.random() < 0.025:
        cout = s + timedelta(hours=r.uniform(4.3, 5.5))  # left early: half day
    return {"in": cin, "out": None if r.random() < t["miss_out_rate"] else cout,
            "dup": r.random() < t["dup_rate"]}


def step_biometric(c: Ctx) -> None:
    from app.modules.hr.models.biometric import HrAdmsRequest, HrBiometricDevice
    from app.modules.hr.models.employee_profile import HrEmployeeProfile

    if c.db.query(HrBiometricDevice).filter(HrBiometricDevice.serial_no == DEVICES[0][0]).first():
        c.note("biometric machines already seeded - kept")
        return
    client = c.demo.client
    leave = _leave_days(c)
    codes = {p.user_id: p.biometric_code for p in c.db.query(HrEmployeeProfile).filter(
        HrEmployeeProfile.user_id.in_([u.id for u in c.people.values()]), HrEmployeeProfile.biometric_code.isnot(None)).all()}
    # Per device, per day: ATTLOG lines.
    batches: dict[tuple[str, date], list[tuple[datetime, str]]] = {}
    c.absent_days: set = set()
    c.wfh_days: set = set()
    for key, u in c.people.items():
        t = c.spec[key]
        if t["policy"] != "biometric" or u.id not in codes:
            continue
        serial = DEVICES[1][0] if t["plant"] == "unit2" else DEVICES[0][0]
        r = random.Random(f"{RNG_SEED}-punch-{key}")
        for d in _workdays(c, key, max(c.start, t["joined"]), c.today - timedelta(days=1)):
            plan = _day_plan(c, key, d, leave.get((u.id, d)), r)
            if plan is None:
                continue
            if plan.get("absent"):
                c.absent_days.add((u.id, d))
                continue
            if plan.get("wfh"):
                c.wfh_days.add((u.id, d))
                continue
            stamps = [plan["in"]]
            if plan["dup"]:
                stamps.append(plan["in"] + timedelta(seconds=r.randint(20, 100)))
            if plan["out"]:
                stamps.append(plan["out"])
            for ts in stamps:
                batches.setdefault((serial, ts.date()), []).append((ts, codes[u.id]))
    # Today: morning punches only, for people whose shift has begun.
    now = datetime.now(IST)
    for key, u in c.people.items():
        t = c.spec[key]
        if t["policy"] != "biometric" or u.id not in codes or t["shift"] != "GEN" or (u.id, c.today) in leave:
            continue
        if c.today not in _workdays(c, key, c.today, c.today):
            continue
        r = random.Random(f"{RNG_SEED}-today-{key}")
        ts = ist(c.today, c.gen_start) + timedelta(minutes=r.gauss(c.spec[key]["late_mean"], 6))
        if ts < now and r.random() < 0.85:
            serial = DEVICES[1][0] if t["plant"] == "unit2" else DEVICES[0][0]
            batches.setdefault((serial, c.today), []).append((ts, codes[u.id]))

    # Machines connect: handshake, a heartbeat with INFO, then the punch batches.
    for serial, _n, _p in DEVICES + [(NEW_DEVICE, None, None)]:
        client.get(f"/iclock/cdata?SN={serial}&options=all&pushver=2.4.1&language=69")
        client.get(f"/iclock/getrequest?SN={serial}&INFO=Ver%206.60%20Apr%2028%202021,{c.rng.randint(40, 90)},0,{c.rng.randint(800, 4000)},192.168.1.{c.rng.randint(20, 200)},10,7,15,0,111")
    stamp = 9999
    n_lines = 0
    for (serial, day), rows in sorted(batches.items()):
        rows.sort()
        body = "\n".join(f"{code}\t{ts:%Y-%m-%d %H:%M:%S}\t{0 if i % 2 == 0 else 1}\t1\t0\t0\t0\t0\t0\t0" for i, (ts, code) in enumerate(rows))
        stamp += 1
        resp = client.post(f"/iclock/cdata?SN={serial}&table=ATTLOG&Stamp={stamp}", content=body.encode(),
                           headers={"Content-Type": "text/plain"})
        if resp.status_code != 200:
            raise SystemExit(f"Machine {serial} upload for {day} refused ({resp.status_code}): {resp.text[:300]}")
        n_lines += len(rows)
        last = c.db.query(HrAdmsRequest).filter(HrAdmsRequest.serial_no == serial).order_by(HrAdmsRequest.id.desc()).first()
        when = max(rows)[0] + timedelta(minutes=c.rng.randint(1, 4))
        if last is not None:
            last.received_at = when
    # The waiting machine sends a small batch too (kept raw until HR approves it).
    client.post(f"/iclock/cdata?SN={NEW_DEVICE}&table=ATTLOG&Stamp=1",
                content=f"7781\t{c.today - timedelta(days=1):%Y-%m-%d} 09:02:11\t0\t1\t0\t0\t0\t0\t0\t0\n".encode(),
                headers={"Content-Type": "text/plain"})
    c.db.commit()

    # HR approves the two plant machines: the stored batches become punches and attendance.
    devices = {d["serial_no"]: d for d in c.call("GET", "/hr/biometric/devices")}
    summary = []
    for serial, name, _p in DEVICES:
        dev = devices[serial]
        c.call("PATCH", f"/hr/biometric/devices/{dev['id']}", json={"name": name, "direction": "both"})
        res = c.call("POST", f"/hr/biometric/devices/{dev['id']}/approve")
        summary.append(f"{serial}: {res['reprocess']['added']} punches, {res['reprocess']['days_evaluated']} days")
    new = devices.get(NEW_DEVICE)
    if new:
        c.call("PATCH", f"/hr/biometric/devices/{new['id']}", json={"name": f"{LABEL} RDC - New machine (not approved yet)"})
    for d in c.db.query(HrBiometricDevice).filter(HrBiometricDevice.serial_no.in_([s for s, *_ in DEVICES])).all():
        d.approved_at = datetime.combine(c.start - timedelta(days=1), time(10, 0)).replace(tzinfo=IST)
        d.first_seen_at = d.approved_at - timedelta(hours=2)
    c.db.commit()
    c.note(f"biometric: {len(batches)} ATTLOG batches, {n_lines} lines; " + "; ".join(summary) + f"; {NEW_DEVICE} waits for approval")


# ── Step 6: phone (GPS) punches ───────────────────────────────────────────

def step_geo(c: Ctx) -> None:
    from decimal import Decimal

    from app.modules.hr.models.punch import HrPunch
    from app.modules.hr.services import approvals as hr_approvals
    from app.modules.hr.services.geo_punch import check_position
    from app.modules.hr.services.punches import derive_days

    phone_people = {k: u for k, u in c.people.items() if c.spec[k]["phone"] and c.spec[k]["policy"] == "self"}
    if c.db.query(HrPunch).filter(HrPunch.source == "gps", HrPunch.user_id.in_([u.id for u in phone_people.values()])).first():
        c.note("phone punches already seeded - kept")
        return
    leave = _leave_days(c)
    loc = {key: (lat, lng) for key, _n, _b, lat, lng, _r in LOCATIONS}
    verified_pairs: set = set()
    outside: list = []
    n_in = 0
    for key, u in phone_people.items():
        t = c.spec[key]
        r = random.Random(f"{RNG_SEED}-geo-{key}")
        home = loc["rdc"] if t["plant"] == "rdc" else loc["unit1"]
        site = r.choice(FIELD_SITES)
        site_days_left = 0
        for d in _workdays(c, key, max(c.start, t["joined"]), c.today - timedelta(days=1)):
            plan = _day_plan(c, key, d, leave.get((u.id, d)), r)
            if plan is None:
                continue
            if plan.get("absent"):
                c.absent_days.add((u.id, d))
                continue
            if plan.get("wfh"):
                c.wfh_days.add((u.id, d))
                continue
            if site_days_left <= 0 and t["field"] and r.random() < t["field_rate"]:
                site = r.choice(FIELD_SITES)
                site_days_left = r.randint(1, 4)
            at_site = site_days_left > 0
            site_days_left -= 1
            for direction, ts in (("in", plan["in"]), ("out", plan["out"])):
                if ts is None:
                    continue
                lat, lng = jitter(*(site[1:3] if at_site else home), r, 900 if at_site else 120)
                chk = check_position(c.db, lat, lng)
                p = HrPunch(user_id=u.id, punched_at=ts.replace(microsecond=0), direction=direction, source="gps",
                            status="verified" if chk["inside"] else "pending", created_by_id=u.id,
                            latitude=Decimal(f"{lat:.7f}"), longitude=Decimal(f"{lng:.7f}"),
                            accuracy_m=Decimal(f"{r.uniform(4, 38):.1f}"), location_id=chk["location_id"],
                            distance_m=chk["distance_m"], reason=None if chk["inside"] else f"{LABEL} {site[3]} ({site[0]})",
                            device_id="Phone")
                c.db.add(p)
                c.db.flush()
                if chk["inside"]:
                    verified_pairs.add((u.id, d))
                    n_in += 1
                else:
                    stamp = ts.astimezone(IST).strftime("%d-%m-%Y %H:%M")
                    hr_approvals.submit(c.db, hr_approvals.GEO_PUNCH_KEY, entity_id=p.id, requester=u,
                                        title=f"{'Check-in' if direction == 'in' else 'Check-out'} outside punch locations - {u.name}, {stamp} ({chk['distance_m']} m from {chk['location_name']})",
                                        reference=f"Punch {stamp}", context={"direction": direction})
                    outside.append((p.id, u, ts))
    derive_days(c.db, verified_pairs, None)
    c.db.commit()

    # Managers decide the outside punches; the last few days stay pending.
    tally = {"approved": 0, "rejected": 0, "pending": 0}
    cutoff = c.today - timedelta(days=4)
    for pid, u, ts in outside:
        if ts.date() >= cutoff:
            tally["pending"] += 1
            continue
        mgr = c.mgr_of(u)
        r = random.Random(f"{RNG_SEED}-geo-decide-{pid}")
        if r.random() < 0.1:
            st, _ = c.decide(f"/hr/punches/geo/{pid}/reject", mgr, {"remarks": "This visit was not planned with me. Raise a regularization with the visit report."})
            tally["rejected" if st < 400 else "pending"] += 1
        else:
            st, body = c.decide(f"/hr/punches/geo/{pid}/approve", mgr, {"remarks": "Site visit confirmed."})
            tally["approved" if st < 400 else "pending"] += 1
            if st >= 400 and tally["pending"] < 3:
                c.note(f"geo punch {pid} left pending: {str(body)[:200]}")

    # Today: two RDC people check in live through My HR (real path, current time).
    live = 0
    for key in ("rnd_engineer", "amit"):
        u = c.people.get(key)
        if u is None or (u.id, c.today) in leave:
            continue
        lat, lng = jitter(*loc["rdc"], c.rng, 60)
        st, _ = c.try_call("POST", "/hr/attendance/me/check-in", u, json={"latitude": lat, "longitude": lng, "accuracy_m": 12.0,
                                                                          "remarks": f"{LABEL} phone check-in"})
        live += st < 400
    c.note(f"phone punches: {n_in} inside a punch location, {len(outside)} outside ({', '.join(f'{v} {k}' for k, v in tally.items())}); "
           f"{live} live check-ins today")


# ── Step 7: WFH, on-duty, absences, regularizations ───────────────────────

def step_corrections(c: Ctx) -> None:
    from app.modules.hr.models.attendance import HrAttendance, HrAttendanceRegularization
    from app.modules.hr.models.leave import HrLeaveRequest

    ids = [u.id for u in c.people.values()]
    if c.db.query(HrAttendanceRegularization).filter(HrAttendanceRegularization.user_id.in_(ids),
                                                     HrAttendanceRegularization.reason.like(f"{LABEL} %")).first():
        c.note("attendance corrections already seeded - kept")
        return
    by_id = {u.id: (k, u) for k, u in c.people.items()}
    absent = sorted(getattr(c, "absent_days", set()))
    wfh = sorted(getattr(c, "wfh_days", set()))

    # WFH days HR marked.
    for uid, d in wfh:
        c.try_call("PUT", "/hr/attendance/entries", json={"user_id": uid, "attendance_date": d.isoformat(),
                                                          "status": "work_from_home", "remarks": f"{LABEL} WFH approved by the manager"})
    # Regularizations: missing OUT punches and some absences.
    rows = c.db.query(HrAttendance).filter(HrAttendance.user_id.in_(ids), HrAttendance.remarks.like("%Missing OUT%")).all()
    reg_tally = {"approved": 0, "rejected": 0, "pending": 0}
    r = random.Random(f"{RNG_SEED}-reg")
    cutoff = c.today - timedelta(days=6)
    todo = [("missing_out", row.user_id, row.attendance_date, row) for row in rows]
    todo += [("absent", uid, d, None) for uid, d in r.sample(absent, min(len(absent), 12))]
    regularized: set = set()
    for kind, uid, d, row in todo:
        if d >= c.today:
            continue
        key, u = by_id[uid]
        if kind == "missing_out":
            ci = row.check_in.astimezone(IST).strftime("%H:%M") if row.check_in else "09:00"
            payload = {"attendance_date": d.isoformat(), "requested_status": "present", "check_in": ci,
                       "check_out": f"{17 + r.randint(0, 1)}:{r.randint(30, 59):02d}" if c.spec[key]["shift"] == "GEN" else None,
                       "reason": f"{LABEL} " + r.choice(["Forgot to punch out, left with the dispatch vehicle.",
                                                         "Machine did not read my finger at exit.",
                                                         "Went out through gate 2 for loading, machine is at gate 1."])}
            if payload["check_out"] is None:
                payload.pop("check_out")
        else:
            payload = {"attendance_date": d.isoformat(), "requested_status": r.choice(["on_duty", "present"]),
                       "reason": f"{LABEL} " + r.choice(["Was at the vendor's works for inspection all day.",
                                                         "Went to the Faridabad labour office for the factory licence renewal.",
                                                         "On duty at the customer site, forgot to inform HR.",
                                                         "Biometric was down at the gate the whole morning."])}
            if payload["requested_status"] == "present":
                payload.update(check_in="09:04", check_out="17:41")
        st, reg = c.try_call("POST", "/hr/attendance/regularizations", u, json=payload)
        if st >= 400:
            continue
        regularized.add((uid, d))
        mgr = c.mgr_of(u)
        if d >= cutoff or mgr is None:
            reg_tally["pending"] += 1
        elif r.random() < 0.2:
            st2, _ = c.decide(f"/hr/attendance/regularizations/{reg['id']}/reject", mgr,
                              {"remarks": "No one saw you at the site that day. It stays as recorded."})
            reg_tally["rejected" if st2 < 400 else "pending"] += 1
        else:
            st2, _ = c.decide(f"/hr/attendance/regularizations/{reg['id']}/approve", mgr, {"remarks": "Confirmed."})
            reg_tally["approved" if st2 < 400 else "pending"] += 1

    # HR marks the remaining no-show days Absent (pending leave days stay as they are).
    pending_leave = set()
    for lr in c.db.query(HrLeaveRequest).filter(HrLeaveRequest.user_id.in_(ids), HrLeaveRequest.status == "pending").all():
        d = lr.from_date
        while d <= lr.to_date:
            pending_leave.add((lr.user_id, d))
            d += timedelta(days=1)
    by_day: dict[date, list[int]] = {}
    for uid, d in absent:
        if (uid, d) not in regularized and (uid, d) not in pending_leave:
            by_day.setdefault(d, []).append(uid)
    n_abs = 0
    for d, uids in sorted(by_day.items()):
        st, _ = c.try_call("PUT", "/hr/attendance/register/bulk", json={
            "attendance_date": d.isoformat(), "user_ids": uids, "status": "absent", "overwrite_existing": False,
            "remarks": f"{LABEL} No punch, no information"})
        n_abs += len(uids) if st < 400 else 0
    # A few on-duty days marked ahead (upcoming site work).
    for key in ("service_engineer", "karan"):
        u = c.people.get(key)
        if u:
            for i in (2, 3):
                c.try_call("PUT", "/hr/attendance/entries", json={
                    "user_id": u.id, "attendance_date": (c.today + timedelta(days=i)).isoformat(), "status": "on_duty",
                    "remarks": f"{LABEL} On duty - commissioning at West Central Railway, Jabalpur"})
    c.note(f"attendance: {len(wfh)} WFH days, {n_abs} absences marked, regularizations "
           + ", ".join(f"{v} {k}" for k, v in reg_tally.items()) + ", on-duty planned for 2 field staff")


# ── Step 8: lifecycle, travel, assets, visitors (scripts/demo/seed_hr.py) ─

def step_other_screens(c: Ctx) -> None:
    from demo import seed_hr as old

    c.demo.data.update({
        "people": c.people, "departments": c.depts, "branch_id": c.branches["unit1"],
        "hr_masters": {"grades": c.grades, "shifts": {"DEMO-GEN": c.shifts["GEN"], **c.shifts},
                       "designations": {k: c.designations.get(f"{LABEL} {c.spec[k]['desig']}") for k in c.spec},
                       "leave_types": {"PL": c.paid_leave_id}},
        "employees": {},
    })
    # The demo HR Manager's HR data access is 'Own + assigned'; HR-side steps run as you (the admin).
    old._hr = lambda demo: demo.me
    old._as_hr = lambda demo, target: demo.me
    make_extra = old._extra_people

    def extra_with_records(demo):
        # The lifecycle people need linked HR records too (see step_employees).
        from app.modules.hr.models.employee_profile import HrEmployeeProfile
        rows = make_extra(demo)
        for k, u in rows.items():
            if k == "joiner":
                continue  # the joining event creates the joiner's record
            if demo.db.query(HrEmployeeProfile).filter(HrEmployeeProfile.user_id == u.id).first() is None:
                demo.db.add(HrEmployeeProfile(user_id=u.id, notes=f"{LABEL} employee record.", created_by_id=demo.me.id))
        demo.db.commit()
        return rows

    old._extra_people = extra_with_records
    for name in ("seed_travel", "seed_assets", "seed_visitors"):
        try:
            getattr(old, name)(c.demo)
        except SystemExit as e:  # demo.call stops with the server's message
            c.db.rollback()
            c.note(f"{name} skipped: {str(e).strip()[:300]}")
        except Exception as e:  # noqa: BLE001 - an older step must not stop the HR demo
            c.db.rollback()
            c.note(f"{name} skipped: {type(e).__name__}: {str(e)[:300]}")


# ── Step 9: safety incidents ──────────────────────────────────────────────

def step_safety(c: Ctx) -> None:
    """Four incidents at different stages: reported, under investigation, actions open, closure asked."""
    from app.modules.hr.models.safety import HrSafetyIncident

    if c.db.query(HrSafetyIncident).filter(HrSafetyIncident.title.like(f"{LABEL} %")).first():
        c.note("safety incidents already seeded - kept")
        return
    p, t = c.people, c.today
    unit1, prod = c.branches["unit1"], c.dept("Production", "unit1")

    def when(days, h, m):
        return datetime.combine(t - timedelta(days=days), time(h, m)).replace(tzinfo=IST).isoformat()

    made = []
    rows = [
        dict(title=f"{LABEL} Near miss - sling slipped while lifting bogie frame", incident_type="near_miss", severity="medium",
             location_text="Assembly bay 2, EOT crane 10 T", occurred_at=when(3, 11, 20),
             description="While lifting a bogie frame the sling slipped on one corner; the load tilted but did not fall. Nobody was under the load.",
             immediate_action="Lift stopped, area cordoned, sling taken out of use.",
             persons=[{"person_type": "employee", "user_id": p["ramesh"].id, "outcome": "no_injury", "occupation": "Fitter"}]),
        dict(title=f"{LABEL} First aid - cut on finger at deburring", incident_type="first_aid", severity="low",
             location_text="Machine shop, deburring table", occurred_at=when(19, 15, 5),
             description="Sharp edge of a machined bracket cut the left index finger during deburring. Gloves were not worn.",
             immediate_action="First aid given at the gate first-aid box; dressing applied.",
             persons=[{"person_type": "employee", "user_id": p["rajesh"].id, "outcome": "first_aid", "injury_nature": "Small cut",
                       "body_part": "Left index finger", "treatment": "Cleaned and dressed at the first-aid box"}]),
        dict(title=f"{LABEL} Injury - foot hit by falling rail clamp", incident_type="injury_no_lost_time", severity="medium",
             location_text="Store yard, rack R4", occurred_at=when(41, 10, 40),
             description="A rail clamp kept on the edge of rack R4 fell on the right foot of the forklift operator while he was picking material.",
             immediate_action="Taken to ESI dispensary; X-ray normal. Rack edge cleared.",
             persons=[{"person_type": "employee", "user_id": p["vikas"].id, "outcome": "medical_treatment", "injury_nature": "Bruise",
                       "body_part": "Right foot", "treatment": "X-ray at ESI dispensary, pain relief, back to work the same day"}]),
        dict(title=f"{LABEL} Property damage - forklift hit the paint booth door", incident_type="property_damage", severity="low",
             location_text="Unit 1, paint booth entrance", occurred_at=when(63, 17, 10),
             description="Forklift reversing with a load hit the paint booth sliding door; the door frame bent.",
             immediate_action="Door blocked open, maintenance informed."),
    ]
    for row in rows:
        st, inc = c.try_call("POST", "/hr/safety/incidents", json={"branch_id": unit1, "department_id": prod, **row})
        if st >= 400:
            c.note(f"safety incident skipped: {str(inc)[:250]}")
            continue
        made.append(inc)
    # Investigations and CAPA on the older three.
    lead = p["maintenance_engineer"].id
    for i, inc in enumerate(made[1:], 1):
        iid = inc["id"]
        c.try_call("POST", f"/hr/safety/incidents/{iid}/start-investigation", json={"investigation_lead_id": lead})
        if i == 1:
            c.try_call("POST", f"/hr/safety/incidents/{iid}/actions", json={
                "action_type": "corrective", "description": "Issue cut-resistant gloves at the deburring table and add them to the SOP.",
                "owner_id": p["production_supervisor"].id, "due_date": (t + timedelta(days=5)).isoformat()})
            continue
        cause = ("housekeeping", "Material kept on the rack edge without a stopper.") if i == 2 else ("unsafe_act", "Reversing without a banksman.")
        c.try_call("PUT", f"/hr/safety/incidents/{iid}/investigation", json={
            "root_cause": cause[1], "root_cause_category": cause[0], "contributing_factors": "Busy dispatch day; aisle partly blocked.",
            "complete": True})
        st, after = c.try_call("POST", f"/hr/safety/incidents/{iid}/actions", json={
            "action_type": "preventive", "description": "Fit edge stoppers on all yard racks." if i == 2 else "Reversing alarm and banksman rule for forklifts.",
            "owner_id": p["store_manager"].id if i == 2 else p["maintenance_engineer"].id, "due_date": (t - timedelta(days=10)).isoformat()})
        if st < 400 and i == 3:
            aid = after["actions"][-1]["id"]
            c.try_call("POST", f"/hr/safety/incidents/{iid}/actions/{aid}/complete", json={
                "remarks": "Reversing alarm fitted; banksman rule added to the forklift SOP.", "completed_on": (t - timedelta(days=12)).isoformat()})
            c.try_call("POST", f"/hr/safety/incidents/{iid}/submit-closure", json={"remarks": "Investigation done and CAPA completed."})
    c.note(f"safety: {len(made)} incidents (reported, under investigation, actions open, closure asked)")


# ── Step 10: lifecycle ────────────────────────────────────────────────────

def step_lifecycle(c: Ctx) -> None:
    """Joining (candidate), confirmations, promotion draft, transfer, exit in notice."""
    from app.modules.hr.models.lifecycle import HrLifecycleEvent

    if c.db.query(HrLifecycleEvent).filter(HrLifecycleEvent.remarks.like(f"{LABEL} %")).first():
        c.note("lifecycle events already seeded - kept")
        return
    p, t = c.people, c.today
    worker = {w["name"].replace(f"{LABEL} ", ""): w["id"] for w in c.workers}
    made, failed = [], []

    def event(label, payload, tick=0):
        st, ev = c.try_call("POST", "/hr/lifecycle/events", json={**payload, "remarks": f"{LABEL} {payload.get('remarks', label)}"})
        if st >= 400:
            failed.append(f"{label}: {str(ev)[:160]}")
            return None
        for it in (ev.get("items") or [])[:tick]:
            c.try_call("PATCH", f"/hr/lifecycle/items/{it['id']}", json={"status": "done", "remarks": f"{LABEL} done"})
        made.append(label)
        return ev

    event("joining (candidate)", {
        "event_type": "joining", "candidate_name": "Ritika Sharma", "candidate_email": "ritika.sharma.demo@example.invalid",
        "effective_date": (t + timedelta(days=12)).isoformat(), "to_department_id": c.dept("Production", "unit1"),
        "to_branch_id": c.branches["unit1"], "to_manager_id": p["production_manager"].id,
        "remarks": "Graduate engineer trainee (mechanical), offer accepted, joins after convocation."}, tick=2)
    event("confirmation (store keeper)", {
        "event_type": "confirmation", "user_id": p["store_keeper"].id, "effective_date": date(2027, 1, 4).isoformat(),
        "remarks": "Six-month probation review due - Store Manager's feedback awaited."}, tick=1)
    event("confirmation (new helper)", {
        "event_type": "confirmation", "user_id": p["manoj"].id, "effective_date": date(2027, 5, 3).isoformat(),
        "remarks": "Trainee helper - review after six months."})
    event("promotion (draft)", {
        "event_type": "promotion", "user_id": p["quality_inspector"].id, "status": "draft",
        "effective_date": (t + timedelta(days=26)).isoformat(), "to_grade_id": c.grades["DEMO-M2"],
        "remarks": "Proposed: QC Inspector to Sr. QC Engineer after the ISO 3834 audit."})
    event("transfer (Unit 2 to Unit 1)", {
        "event_type": "transfer", "user_id": p["anil"].id, "effective_date": date(t.year + 1, 1, 1).isoformat(),
        "to_branch_id": c.branches["unit1"], "to_department_id": c.dept("Production", "unit1"),
        "to_manager_id": p["production_supervisor"].id, "remarks": "Paint shop moves to Unit 1 from January."}, tick=1)
    if "Bablu Kumar" in worker:
        event("exit in notice", {
            "event_type": "exit", "profile_id": worker["Bablu Kumar"], "exit_type": "resignation",
            "resignation_date": (t - timedelta(days=10)).isoformat(), "last_working_day": (t + timedelta(days=20)).isoformat(),
            "notice_period_days": 30, "exit_reason": "Moving back to his village (Darbhanga)", "handover_to_id": p["store_manager"].id,
            "remarks": "Serving notice; safety shoes and ID card to be returned."}, tick=1)
    c.note(f"lifecycle: {', '.join(made) or 'none'}" + (f"; skipped: {'; '.join(failed)}" if failed else ""))


# ── Step 0: HR approval workflows on ──────────────────────────────────────

HR_WORKFLOWS = ("hr.leave", "hr.attendance_regularisation", "hr.travel", "hr.geo_punch")


def step_workflows(c: Ctx) -> None:
    """Workflows are off by default (approval_engine.WORKFLOWS_ON_BY_DEFAULT), and an off workflow approves
    every request at once. Switch the HR ones on with their default stage (reporting manager, HR approvers
    may also decide), so the demo has pending, approved and rejected requests."""
    switched = []
    for key in HR_WORKFLOWS:
        wf = c.call("GET", f"/organization/workflows/{key}")["workflow"]
        if wf["is_active"]:
            continue
        stages = [{k: st.get(k) for k in ("name", "approver_rule", "rule_config", "approval_mode", "conditions",
                                          "skip_if_no_approver", "escalate_after_hours", "escalation_rule", "escalation_config")}
                  for st in wf["stages"]]
        for st in stages:
            st["rule_config"] = st["rule_config"] or {}
            st["conditions"] = st["conditions"] or []
            st["escalation_config"] = st["escalation_config"] or {}
        c.call("PUT", f"/organization/workflows/{key}", json={"stages": stages, "is_active": True})
        switched.append(key)
    c.note(f"approval workflows switched on: {', '.join(switched) or 'already on'}")


# ── Runner ────────────────────────────────────────────────────────────────

STEPS = [step_masters, step_workflows, step_people, step_employees, step_workers, step_documents, step_leave, step_biometric,
         step_geo, step_corrections, step_safety, step_lifecycle, step_other_screens]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--me", help="your portal email (default: first active admin)")
    p.add_argument("--dry-run", action="store_true", help="seed inside one transaction and roll it back")
    p.add_argument("--no-snapshot", action="store_true", help="skip the pg_dump (not recommended)")
    p.add_argument("--restore", action="store_true", help="restore the latest pre-demo snapshot")
    a = p.parse_args()

    url = guard_local_database()
    import seed_demo
    if a.restore:
        seed_demo.restore(url)
        return
    if not a.dry_run and not a.no_snapshot:
        seed_demo.snapshot(url)

    from fastapi.testclient import TestClient

    from app.db.session import SessionLocal, engine, get_db
    from app.main import app
    from app.modules.main.models.user import User
    from demo._common import stub_side_effects

    sp = stub_side_effects()
    conn = outer = None
    if a.dry_run:
        from sqlalchemy.orm import Session
        conn = engine.connect()
        outer = conn.begin()
        db = Session(bind=conn, join_transaction_mode="create_savepoint", autoflush=False)
        app.dependency_overrides[get_db] = lambda: db
    else:
        db = SessionLocal()
    me = (db.query(User).filter(User.email == a.me).first() if a.me else
          db.query(User).filter(User.role == "admin", User.is_active == True, ~User.email.like("demo.%")).order_by(User.id).first())  # noqa: E712
    if not me:
        raise SystemExit("No active admin user found - pass --me with your portal email.")
    demo = Demo(db=db, client=TestClient(app), me=me, sp=sp)
    c = Ctx(demo)
    print(f"HR demo: {c.start} to {c.today} ({WINDOW_DAYS} days), acting admin {me.email}" + (" [DRY RUN]" if a.dry_run else ""))
    t0 = _time.time()
    try:
        for step in STEPS:
            print(f"\n== {step.__name__.removeprefix('step_')} ==")
            s0 = _time.time()
            step(c)
            print(f"  ({_time.time() - s0:.1f}s)")
    finally:
        if a.dry_run:
            db.close()
            outer.rollback()
            conn.close()
            print("\nDry run: everything rolled back.")
        else:
            db.close()
    print(f"\nDone in {_time.time() - t0:.0f}s.")


if __name__ == "__main__":
    main()
