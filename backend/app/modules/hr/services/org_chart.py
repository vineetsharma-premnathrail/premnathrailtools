"""HR › Org Chart — the chart itself (one payload). Snapshots, positions screens and
reporting-change requests were removed (owner, 2026-12-04).

`build_graph()` returns every person (and open seat) with their manager, the
team counts and the departments, in five queries: people, departments,
positions + holders, company / financial year, and — only for HR editors — the
requests waiting for approval. It never selects a PII column of the employee
record (HrEmployeeProfile.PII_FIELDS); the chart shows business identity only.
The chart is deliberately exempt from data scope (owner decision): everybody who
may open HR › Org Chart or My HR sees the whole company.

Who is on it: people with a working portal login (not a shared mailbox) and
people without a login, none of whom have exited. Contract labour is hidden
unless asked for and is counted separately. A person's line comes from their
reporting manager (User.reporting_manager_id; for people without a login the
supervisor on their HR record). Reporting loops in the data are broken for
drawing and reported to HR editors only. A vacant seat hangs under the holder of
the nearest filled position above it.
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import settings
from app.core.permission_registry import can_perform
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.masters import HrDesignation, HrGrade
from app.modules.hr.models.org_structure import HrPosition, HrPositionAssignment, HrReportingChange
from app.modules.hr.services.calendar import today_ist
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.company import Company
from app.modules.organization.models.company_financial_year import CompanyFinancialYear
from app.modules.organization.models.department import Department

logger = logging.getLogger(__name__)

# Shared / generic mailboxes that exist in Azure but are not people (same list as services/employees.py).
from app.modules.hr.services.employees import _EXCLUDED_MAILBOX_LOCAL_PARTS  # noqa: E402



def people_filter_portable():
    """services.employees.people_filter() without Postgres-only split_part, so the same rule runs on SQLite
    (tests): our own tenant domain when set, and not a shared mailbox."""
    conds = [~func.lower(User.email).like(f"{lp}@%") for lp in _EXCLUDED_MAILBOX_LOCAL_PARTS]
    domain = (settings.DOMAIN_EMAIL or "").strip().lstrip("@").lower()
    if domain:
        conds.append(func.lower(User.email).like(f"%@{domain}"))
    return and_(*conds)


def node_key(user_id: int | None, profile_id: int | None) -> str:
    return f"u{user_id}" if user_id else f"p{profile_id}"


# ── Permissions of the viewer (what the page may offer) ────────────────────

def viewer_can(user: User) -> dict:
    # Positions, reporting-change requests, the change log and snapshots were removed (owner, 2026-12-04);
    # their flags stay in the payload as False so older clients keep working.
    return {
        "manage_positions": False, "create_positions": False, "delete_positions": False,
        "propose": False, "approve": False,
        "export": can_perform(user, "hr", "org_chart", "export"),
        "view_log": False, "view_snapshots": False, "create_snapshot": False,
        "view_hr_extras": can_perform(user, "hr", "org_chart", "edit"),
    }


def _org_info(db: Session, today: date) -> dict:
    row = (db.query(Company.name, CompanyFinancialYear.fiscal_year_code, CompanyFinancialYear.name)
           .outerjoin(CompanyFinancialYear, and_(CompanyFinancialYear.start_date <= today, CompanyFinancialYear.end_date >= today))
           .order_by(Company.id.asc()).first())
    name = row[0] if row else None
    fy = (row[1] or row[2]) if row and (row[1] or row[2]) else None
    if fy is None:  # no financial year defined: April to March
        start = today.year if today.month >= 4 else today.year - 1
        fy = f"FY {start}-{str(start + 1)[-2:]}"
    return {"name": name, "fy_label": fy}


# ── The graph ──────────────────────────────────────────────────────────────

def build_graph(db: Session, viewer: User | None = None, *, include_vacant: bool = True, include_workers: bool = True,
                include_contract: bool = False) -> dict:
    """The whole chart. `viewer` None = the public shape used for snapshots (no HR block, no `can`)."""
    today = today_ist()
    hr_extras = viewer is not None and can_perform(viewer, "hr", "org_chart", "edit")
    P = HrEmployeeProfile

    # Q1 — people with a login, with their HR record when there is one, plus people without a login.
    dept_id = func.coalesce(P.department_id, User.department_id)
    rows = (
        db.query(
            User.id.label("uid"), User.name.label("uname"), User.email.label("uemail"), User.profile_photo_url.label("photo"),
            User.reporting_manager_id.label("umgr"), User.is_partner.label("partner"), User.date_of_joining.label("udoj"), User.designation.label("udesig"),
            User.department.label("udept"), User.department_id.label("udept_id"), User.branch_id.label("ubranch"),
            P.id.label("pid"), P.full_name.label("pname"), P.employee_code.label("code"), P.worker_type.label("wtype"),
            P.employment_status.label("estatus"), P.reporting_profile_id.label("psup"), P.reporting_manager_id.label("pmgr"),
            P.work_email.label("pemail"), P.date_of_joining.label("pdoj"), P.department_id.label("pdept_id"),
            P.branch_id.label("pbranch"), HrDesignation.name.label("desig"), Department.name.label("dept"),
            Branch.name.label("branch"), HrGrade.name.label("grade"),
        )
        .select_from(User).join(P, P.user_id == User.id, full=True)
        .outerjoin(Department, Department.id == dept_id)
        .outerjoin(HrDesignation, HrDesignation.id == P.designation_id)
        .outerjoin(HrGrade, HrGrade.id == P.grade_id)
        .outerjoin(Branch, Branch.id == func.coalesce(P.branch_id, User.branch_id))
        .filter(or_(User.id.is_(None), and_(User.is_active.is_(True), people_filter_portable())))
        .filter(or_(P.id.is_(None), P.employment_status != "exited"))
        .all()
    )
    rows = sorted(rows, key=lambda r: (((r.uname or r.pname) or "").lower(), r.uid or 0, r.pid or 0))

    contract_total = 0
    people: dict[str, dict] = {}
    user_key: dict[int, str] = {}
    profile_key: dict[int, str] = {}
    raw: dict[str, Any] = {}
    no_hr_record: dict[int, int | None] = {}
    for r in rows:
        key = node_key(r.uid, r.pid)
        # Only people HR has added (an HR employee record) are on the chart; Directors (Partners) always are,
        # as the top of the structure (owner, 2026-12-04). Portal accounts without an HR record stay off it.
        if r.pid is None and not r.partner:
            if r.uid is not None:
                no_hr_record[r.uid] = r.umgr  # a working account HR has not recorded yet: its own manager is looked through
            continue
        is_contract = r.pid is not None and r.wtype == "contract"
        if is_contract:
            contract_total += 1
            if not include_contract:
                continue
        if r.uid is None and not include_workers:
            continue
        if r.uid is not None:
            user_key[r.uid] = key
        if r.pid is not None:
            profile_key[r.pid] = key
        raw[key] = r
        people[key] = {
            "key": key, "kind": "person", "user_id": r.uid, "profile_id": r.pid,
            "name": (r.uname if r.uid else r.pname) or "-", "employee_code": r.code,
            # A Director with no designation on record still reads as Director on the card.
            "designation": r.desig or r.udesig or ("Director" if r.partner else None), "department_id": r.pdept_id or r.udept_id, "department": r.dept or r.udept,
            "branch_id": r.pbranch or r.ubranch, "branch": r.branch, "photo_url": r.photo if r.uid else None,
            "work_email": r.uemail if r.uid else (r.pemail or None), "has_login": r.uid is not None,
            "is_director": bool(r.partner),
            "position_id": None, "position_code": None, "position_title": None, "manager_key": None,
            "direct_count": 0, "total_count": 0, "vacant_seats": 0, "vacant_since": None, "hr": None,
        }

    # Manager keys. A manager who has no HR record yet is looked through to the nearest manager above who is on the chart
    # (HR is told); a manager who left, or is hidden, leaves the person at the top (HR is told why).
    manager_left: set[str] = set()
    manager_not_in_hr: set[str] = set()

    def _through_no_hr(uid: int | None, key: str) -> str | None:
        if uid in user_key:
            return user_key[uid]
        if uid in no_hr_record:
            manager_not_in_hr.add(key)
            seen: set[int] = set()
            cur: int | None = uid
            while cur in no_hr_record and cur not in seen:
                seen.add(cur)
                cur = no_hr_record[cur]
            return user_key.get(cur) if cur is not None else None
        if uid:
            manager_left.add(key)
        return None

    parent: dict[str, str | None] = {}
    for key, r in raw.items():
        mk = None
        if r.uid is not None:
            mk = _through_no_hr(r.umgr, key)
        else:
            mk = profile_key.get(r.psup) if r.psup else None
            if mk is None and r.pmgr:
                mk = _through_no_hr(r.pmgr, key)
            if mk is None and r.psup and key not in manager_not_in_hr:
                manager_left.add(key)
        parent[key] = mk if mk != key else None

    loops = _break_loops(parent)
    for key, mk in parent.items():
        people[key]["manager_key"] = mk

    # Q2 — departments.
    dept_rows = db.query(Department, Branch.name).outerjoin(Branch, Branch.id == Department.branch_id).order_by(Department.code.asc()).all()

    # Q3 — positions with their holders (history included, to know when a seat was last vacated).
    A, PP = HrPositionAssignment, HrEmployeeProfile
    pos_rows = (
        db.query(
            HrPosition, HrDesignation.name.label("desig"), Department.name.label("dept"), Branch.name.label("branch"),
            A.id.label("aid"), A.profile_id.label("a_profile"), A.valid_from.label("a_from"), A.valid_to.label("a_to"),
            A.is_primary.label("a_primary"), PP.employment_status.label("h_status"), PP.date_of_exit.label("h_exit"),
            User.is_active.label("h_active"),
        )
        .select_from(HrPosition)
        .outerjoin(HrDesignation, HrDesignation.id == HrPosition.designation_id)
        .outerjoin(Department, Department.id == HrPosition.department_id)
        .outerjoin(Branch, Branch.id == HrPosition.branch_id)
        .outerjoin(A, A.position_id == HrPosition.id)
        .outerjoin(PP, PP.id == A.profile_id)
        .outerjoin(User, User.id == PP.user_id)
        .order_by(HrPosition.code.asc(), A.id.asc())
        .all()
    )
    positions: dict[int, dict] = {}
    for r in pos_rows:
        pos = positions.get(r.HrPosition.id)
        if pos is None:
            p = r.HrPosition
            pos = positions[p.id] = {
                "id": p.id, "code": p.code, "title": p.title, "status": p.status, "headcount": p.headcount,
                "parent_id": p.reports_to_position_id, "desig": r.desig, "dept": r.dept, "dept_id": p.department_id,
                "branch": r.branch, "branch_id": p.branch_id, "created": p.created_at,
                "open_holders": [],          # profile ids holding now (people who still work here)
                "last_vacated": None,
            }
        if r.aid is None:
            continue
        works_here = r.h_status != "exited" and (r.h_active is None or r.h_active)
        if r.a_to is None and r.a_primary and works_here:
            pos["open_holders"].append(r.a_profile)
        else:
            gone = r.a_to if r.a_to is not None else r.h_exit
            if gone and (pos["last_vacated"] is None or gone > pos["last_vacated"]):
                pos["last_vacated"] = gone

    position_of_profile: dict[int, int] = {}
    holder_keys: dict[int, list[str]] = {}
    for pid_, pos in positions.items():
        keys = []
        for prof_id in pos["open_holders"]:
            position_of_profile[prof_id] = pid_
            k = profile_key.get(prof_id)
            if k is not None:
                keys.append(k)
        holder_keys[pid_] = keys
    for prof_id, pid_ in position_of_profile.items():
        k = profile_key.get(prof_id)
        if k is None:
            continue
        pos = positions[pid_]
        people[k]["position_id"], people[k]["position_code"], people[k]["position_title"] = pid_, pos["code"], pos["title"]

    # Vacant seats: one card per active position that has seats open.
    vacant_nodes: dict[str, dict] = {}
    vacant_total = 0
    open_positions = [p for p in positions.values() if p["status"] != "closed"]
    for pos in open_positions:
        seats = pos["headcount"] - len(pos["open_holders"]) if pos["status"] == "active" else 0
        if seats <= 0:
            continue
        vacant_total += seats
        since = pos["last_vacated"] or (pos["created"].date() if pos["created"] else None)
        nearest = _nearest_filled_holder(pos["parent_id"], positions, holder_keys)
        vkey = f"v{pos['id']}"
        vacant_nodes[vkey] = {
            "key": vkey, "kind": "vacant", "user_id": None, "profile_id": None, "name": pos["title"], "employee_code": None,
            "designation": pos["desig"], "department_id": pos["dept_id"], "department": pos["dept"], "branch_id": pos["branch_id"],
            "branch": pos["branch"], "photo_url": None, "work_email": None, "has_login": False, "is_director": False, "position_id": pos["id"],
            "position_code": pos["code"], "position_title": pos["title"], "manager_key": nearest if nearest in people else None,
            "direct_count": 0, "total_count": 0, "vacant_seats": seats, "vacant_since": since, "hr": None,
        }

    # Team counts, levels.
    children: dict[str, list[str]] = defaultdict(list)
    for key, node in people.items():
        if node["manager_key"]:
            children[node["manager_key"]].append(key)
    order = _postorder(people, children)
    for key in order:
        total = 0
        for c in children.get(key, []):
            total += 1 + people[c]["total_count"]
        people[key]["direct_count"] = len(children.get(key, []))
        people[key]["total_count"] = total
    roots = [k for k, n in people.items() if not n["manager_key"]]
    loners = [k for k in roots if not children.get(k)]
    levels = _levels([k for k in roots if children.get(k)], children)
    for v in vacant_nodes.values():
        if v["manager_key"]:
            people[v["manager_key"]]["vacant_seats"] += v["vacant_seats"]

    # Q4 (HR editors) — requests waiting for approval.
    pending: dict[int, str] = {}
    if hr_extras:
        pending = {pid_: no for pid_, no in db.query(HrReportingChange.subject_profile_id, HrReportingChange.change_no)
                   .filter(HrReportingChange.status == "pending").all()}
        for key, node in people.items():
            r = raw[key]
            mismatch = False
            pos = positions.get(position_of_profile.get(r.pid)) if r.pid else None
            if pos is not None and pos["parent_id"]:
                parent_holders = holder_keys.get(pos["parent_id"]) or []
                mismatch = bool(parent_holders) and node["manager_key"] not in parent_holders
            node["hr"] = {
                "employment_status": r.estatus or "active", "worker_type": r.wtype or "office", "grade": r.grade,
                "date_of_joining": (r.udoj or r.pdoj) if r.uid else r.pdoj,
                "pending_change_no": pending.get(r.pid) if r.pid else None, "structure_mismatch": mismatch,
                "over_headcount": bool(pos and len(pos["open_holders"]) > pos["headcount"]),
                "manager_left": key in manager_left, "manager_not_in_hr": key in manager_not_in_hr,
            }

    # Departments that have somebody or an open seat.
    members: dict[int, int] = defaultdict(int)
    for n in people.values():
        if n["department_id"]:
            members[n["department_id"]] += 1
    vacant_by_dept: dict[int, int] = defaultdict(int)
    for v in vacant_nodes.values():
        if v["department_id"]:
            vacant_by_dept[v["department_id"]] += v["vacant_seats"]
    departments = []
    for d, bname in dept_rows:
        if not members.get(d.id) and not vacant_by_dept.get(d.id):
            continue
        heads = [d.head_user_id, d.secondary_head_user_id, *(d.additional_head_user_ids or [])]
        departments.append({
            "id": d.id, "name": d.name, "code": d.code, "branch_id": d.branch_id, "branch": bname,
            "head_keys": [user_key[h] for h in dict.fromkeys(heads) if h and h in user_key],
            "member_count": members.get(d.id, 0), "vacant_seats": vacant_by_dept.get(d.id, 0),
        })

    nodes = list(people.values())
    edges = [{"source": n["manager_key"], "target": n["key"], "kind": "reports"} for n in nodes if n["manager_key"]]
    if include_vacant:
        nodes += list(vacant_nodes.values())
        edges += [{"source": v["manager_key"], "target": v["key"], "kind": "vacancy"} for v in vacant_nodes.values() if v["manager_key"]]

    employees = sum(1 for r in raw.values() if not (r.pid is not None and r.wtype == "contract"))
    out = {
        "generated_at": datetime.now(timezone.utc), "as_of_date": today, "org": _org_info(db, today),
        "counts": {
            "employees": employees,
            "workers": sum(1 for r in raw.values() if r.uid is None and not (r.pid is not None and r.wtype == "contract")),
            "departments": sum(1 for d in departments if d["member_count"]),
            "levels": levels, "positions": len(open_positions), "vacant": vacant_total, "contract_labour": contract_total,
            "no_reporting_line": len(loners),
        },
        "nodes": nodes, "edges": edges, "departments": departments, "can": {}, "reporting_change_enabled": None, "data_check": None,
    }
    if viewer is not None:
        out["can"] = viewer_can(viewer)
    if hr_extras:
        out["data_check"] = {
            "loops": [[people[k]["name"] for k in loop if k in people] for loop in loops],
            "manager_left": sorted(people[k]["name"] for k in manager_left if k in people),
            "manager_not_in_hr": sorted(people[k]["name"] for k in manager_not_in_hr if k in people),
        }
    return out


def _break_loops(parent: dict[str, str | None]) -> list[list[str]]:
    """Cut one edge of every reporting loop so the tree can be drawn. Returns the members of each loop."""
    state: dict[str, int] = {}
    loops: list[list[str]] = []
    for start in parent:
        path: list[str] = []
        cur: str | None = start
        while cur is not None and state.get(cur, 0) == 0:
            state[cur] = 1
            path.append(cur)
            cur = parent.get(cur)
        if cur is not None and state.get(cur) == 1:
            loops.append(path[path.index(cur):])
            parent[path[-1]] = None
        for k in path:
            state[k] = 2
    return loops


def _postorder(people: dict[str, dict], children: dict[str, list[str]]) -> list[str]:
    order: list[str] = []
    seen: set[str] = set()
    for root in people:
        if root in seen:
            continue
        stack = [(root, False)]
        while stack:
            k, done = stack.pop()
            if done:
                order.append(k)
                continue
            if k in seen:
                continue
            seen.add(k)
            stack.append((k, True))
            for c in children.get(k, []):
                if c not in seen:
                    stack.append((c, False))
    return order


def _levels(roots: list[str], children: dict[str, list[str]]) -> int:
    deepest = 0
    frontier = list(roots)
    seen = set(frontier)
    while frontier:
        deepest += 1
        nxt: list[str] = []
        for k in frontier:
            for c in children.get(k, []):
                if c not in seen:
                    seen.add(c)
                    nxt.append(c)
        frontier = nxt
    return deepest


def _nearest_filled_holder(parent_id: int | None, positions: dict[int, dict], holder_keys: dict[int, list[str]]) -> str | None:
    seen: set[int] = set()
    while parent_id and parent_id not in seen:
        seen.add(parent_id)
        keys = holder_keys.get(parent_id)
        if keys:
            return keys[0]
        pos = positions.get(parent_id)
        parent_id = pos["parent_id"] if pos else None
    return None


def record_export(db: Session, user: User, *, fmt: str, view: str, node_count: int) -> None:
    record_audit(db, entity_type="hr_org_chart", entity_id=None, action="exported", module_key="hr",
                 summary=f"{user.name} exported the org chart as {fmt.upper()} (view: {view}, {node_count} people)", user_id=user.id)
