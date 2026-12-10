"""HR attendance reports for any date range (2026-12-10).

Unlike the statutory registers (one stored row per plant + period, the Word file is the
register of record), these are working reports: built on request from the live data and
downloaded straight away as Excel, PDF or Word. Nothing is stored; each download is audited.

  summary   one row per employee: present / half day / absent / leave / holidays / weekly
            offs / not marked / late days, + approved OT hours when asked
  daywise   day-by-day status codes per employee (+ an OT-hours grid when asked)
  overtime  every APPROVED overtime entry in the range
  leave     every approved leave request that touches the range
  late      every day an employee checked in after the shift's grace time

Who is in a report: every HR record (with or without a portal login) whose plant - the
assignment on the range's last day, else the record's own plant - is one of the plants
asked for, employed for at least one day of the range. Exited employees are left out
unless `include_exited` is on; then those who left during the range are listed with
their exit date (days after the exit are blank, not absent)."""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.leave import HrLeaveRequest, HrLeaveType
from app.modules.hr.models.overtime import HrOvertime
from app.modules.hr.services import assignments as asg
from app.modules.hr.services.attendance import day_view, fmt_time
from app.modules.hr.services.calendar import CalendarCache, daterange, person_name, today_ist
from app.modules.hr.services.registers import CODE_LEGEND, CODES
from app.modules.main.models.user import User
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.department import Department

REPORT_TYPES = {
    "summary": "Attendance summary (per employee)",
    "daywise": "Day-wise attendance (status per day)",
    "overtime": "Overtime details (approved)",
    "leave": "Leave taken",
    "late": "Late coming",
}
# Reports that can carry overtime next to attendance.
WITH_OT = ("summary", "daywise")
FORMATS = ("xlsx", "pdf", "docx")
MAX_DAYS = 366
DAYS_PER_PAGE_BLOCK = 16  # day-wise grid in Word / PDF: one table per 16 days so the columns stay readable
USABLE_IN = 7.17  # page width the Word renderer fills (inches)


def _fmt(d: date | None) -> str:
    return d.strftime("%d-%m-%Y") if d else ""


def _widths(raw: list[float]) -> list[float]:
    total = sum(raw) or 1
    return [round(w / total * USABLE_IN, 3) for w in raw]


def check_range(date_from: date, date_to: date) -> None:
    if date_to < date_from:
        raise HTTPException(status_code=400, detail=f"'To' date {_fmt(date_to)} is before 'From' date {_fmt(date_from)} — swap the dates.")
    if date_from > today_ist():
        raise HTTPException(status_code=400, detail=f"'From' date {_fmt(date_from)} is in the future — there is no attendance yet. Pick today or a past date.")
    days = (date_to - date_from).days + 1
    if days > MAX_DAYS:
        raise HTTPException(status_code=400, detail=f"The range is {days} days; a report covers at most {MAX_DAYS} days (one year). "
                                                    "Pick a shorter range, or download it year by year.")


def employees(db: Session, branch_ids: set[int] | None, start: date, end: date, *, department_id: int | None,
              include_exited: bool) -> list[tuple[User | None, HrEmployeeProfile, int | None]]:
    """(account or None, HR record, plant id) of everyone in scope for start..end. branch_ids None = every plant."""
    slices = asg.as_of(db, end)
    rows = db.query(HrEmployeeProfile, User).outerjoin(User, HrEmployeeProfile.user_id == User.id).all()
    out = []
    for p, u in rows:
        exited = p.employment_status == "exited" or (p.date_of_exit is not None and p.date_of_exit <= end)
        if exited and not include_exited:
            continue
        if p.date_of_exit and p.date_of_exit < start:
            continue  # left before the range: not a single day to report
        joined = u.date_of_joining if u is not None else p.date_of_joining
        if joined and joined > end:
            continue
        if department_id and p.department_id != department_id:
            continue
        s = slices.get(u.id) if u is not None else None
        plant = s.branch_id if s is not None else (p.branch_id or (u.branch_id if u is not None else None))
        if branch_ids is not None and plant not in branch_ids:
            continue
        out.append((u, p, plant))
    out.sort(key=lambda r: ((r[1].employee_code or "~"), person_name(r[1], r[0])))
    return out


def _joined(u: User | None, p: HrEmployeeProfile) -> date | None:
    return u.date_of_joining if u is not None else p.date_of_joining


def _status_text(p: HrEmployeeProfile) -> str:
    if p.date_of_exit:
        return f"Exited {_fmt(p.date_of_exit)}"
    return "Exited" if p.employment_status == "exited" else "Active"


def _facts(db: Session, title_scope: str, start: date, end: date, opts: list[str]) -> list[tuple[str, str | None]]:
    from app.modules.organization.models.company import Company
    company = db.query(Company).first()
    return [("Company", (getattr(company, "legal_name", None) or getattr(company, "name", None)) if company else None),
            ("Plant / department", title_scope), ("Period", f"{_fmt(start)} to {_fmt(end)}"),
            ("Included", ", ".join(opts)), ("Generated", _fmt(today_ist()))]


def _day_grid(db: Session, emps, start: date, end: date):
    """Per employee: list of (date, DayView | None) — None outside employment (before joining / after exit)."""
    ids = [p.id for _u, p, _b in emps]
    att = {(r.profile_id, r.attendance_date): r for r in db.query(HrAttendance).filter(
        HrAttendance.profile_id.in_(ids or [-1]), HrAttendance.attendance_date >= start, HrAttendance.attendance_date <= end).all()}
    cache = CalendarCache(db)
    cache.prefetch_roster(ids, start, end)
    today = today_ist()
    out = {}
    for u, p, _b in emps:
        ctx = cache.context(u, p, load_profile=False)
        joined = _joined(u, p)
        days = []
        for d in daterange(start, end):
            if (joined and d < joined) or (p.date_of_exit and d > p.date_of_exit) or d > today:
                days.append((d, None))
            else:
                days.append((d, day_view(cache, ctx, d, att.get((p.id, d)), today)))
        out[p.id] = days
    return out


def _ot_by_day(db: Session, ids: list[int], start: date, end: date) -> dict[tuple[int, date], int]:
    out: dict[tuple[int, date], int] = {}
    for o in db.query(HrOvertime).filter(HrOvertime.profile_id.in_(ids or [-1]), HrOvertime.status == "approved",
                                         HrOvertime.work_date >= start, HrOvertime.work_date <= end).all():
        key = (o.profile_id, o.work_date)
        out[key] = out.get(key, 0) + (o.approved_minutes or 0)
    return out


def _hours(minutes: int) -> str:
    return f"{minutes / 60:.2f}" if minutes else ""


# ─────────────────────────── the reports ───────────────────────────
def _summary(db, emps, start, end, with_ot, names):
    grid = _day_grid(db, emps, start, end)
    ot = _ot_by_day(db, [p.id for _u, p, _b in emps], start, end) if with_ot else {}
    cols = ["Emp code", "Name", "Plant", "Department", "Status", "Present", "Half days", "Absent", "Leave", "Holidays",
            "Weekly offs", "Not marked", "Late days"]
    widths = [0.6, 1.3, 0.7, 0.8, 0.75, 0.5, 0.45, 0.45, 0.45, 0.5, 0.5, 0.5, 0.45]
    if with_ot:
        cols += ["OT days", "OT hours"]
        widths += [0.45, 0.5]
    rows = []
    for u, p, b in emps:
        t = {"present": 0, "half_day": 0, "absent": 0, "on_leave": 0, "holiday": 0, "weekly_off": 0, "unmarked": 0, "late": 0}
        for _d, v in grid[p.id]:
            if v is None or not v.status:
                continue
            s = "present" if v.status in ("on_duty", "work_from_home") else v.status
            if s in t:
                t[s] += 1
            if v.late_minutes:
                t["late"] += 1
        row = [p.employee_code or "", person_name(p, u), names["branch"].get(b, ""), names["dept"].get(p.department_id, ""),
               _status_text(p), str(t["present"]), str(t["half_day"]), str(t["absent"]), str(t["on_leave"]), str(t["holiday"]),
               str(t["weekly_off"]), str(t["unmarked"]), str(t["late"])]
        if with_ot:
            mine = [m for (pid, _d), m in ot.items() if pid == p.id and m]
            row += [str(len(mine)), f"{sum(mine) / 60:.2f}"]
        rows.append(row)
    return [{"heading": f"Attendance summary ({len(rows)} employees)", "columns": cols, "rows": rows,
             "widths": _widths(widths), "empty": "No employees match these filters."}], \
        "Present includes on duty and work from home. Half days are counted separately (each is half a day present)."


def _daywise(db, emps, start, end, with_ot, names, fmt):
    grid = _day_grid(db, emps, start, end)
    ot = _ot_by_day(db, [p.id for _u, p, _b in emps], start, end) if with_ot else {}
    dates = list(daterange(start, end))
    blocks = [dates] if fmt == "xlsx" else [dates[i:i + DAYS_PER_PAGE_BLOCK] for i in range(0, len(dates), DAYS_PER_PAGE_BLOCK)]
    sections = []

    def label(u, p):
        return f"{p.employee_code or ''} {person_name(p, u)}".strip()

    for blk in blocks:
        head = f"{_fmt(blk[0])} to {_fmt(blk[-1])}"
        n = len(blk)
        cols = ["Employee"] + [d.strftime("%d %b") if fmt == "xlsx" else d.strftime("%d") for d in blk]
        widths = [1.4] + [max((USABLE_IN - 1.4) / max(n, 1), 0.3)] * n
        rows = []
        for u, p, _b in emps:
            day_map = dict(grid[p.id])
            rows.append([label(u, p)] + [("" if day_map[d] is None else CODES.get(day_map[d].status or "", "")) for d in blk])
        sections.append({"heading": f"Attendance, {head}", "columns": cols, "rows": rows, "widths": _widths(widths),
                         "empty": "No employees match these filters."})
        if with_ot:
            ot_rows = [[label(u, p)] + [_hours(ot.get((p.id, d), 0)) for d in blk] for u, p, _b in emps
                       if any(ot.get((p.id, d)) for d in blk)]
            sections.append({"heading": f"Overtime hours (approved), {head}", "columns": cols, "rows": ot_rows,
                             "widths": _widths(widths), "empty": "No approved overtime in these days."})
    return sections, CODE_LEGEND + ". Blank = not employed on that day (before joining / after exit) or a future day."


def _overtime(db, emps, start, end, names):
    by_id = {p.id: (u, p, b) for u, p, b in emps}
    rows = []
    q = db.query(HrOvertime).filter(HrOvertime.profile_id.in_(list(by_id) or [-1]), HrOvertime.status == "approved",
                                    HrOvertime.work_date >= start, HrOvertime.work_date <= end)
    total = 0
    for o in sorted(q.all(), key=lambda o: (o.work_date, by_id[o.profile_id][1].employee_code or "~")):
        u, p, b = by_id[o.profile_id]
        decider = db.get(User, o.decided_by_id) if o.decided_by_id else None
        total += o.approved_minutes or 0
        rows.append([_fmt(o.work_date), p.employee_code or "", person_name(p, u), names["branch"].get(b, ""),
                     f"{(o.claimed_minutes or 0) / 60:.2f}", f"{(o.approved_minutes or 0) / 60:.2f}", o.request_no,
                     (decider.name or decider.email) if decider else ""])
    return [{"heading": f"Approved overtime ({len(rows)} entries, {total / 60:.2f} hours)",
             "columns": ["Date", "Emp code", "Name", "Plant", "Claimed hrs", "Approved hrs", "Request no.", "Approved by"],
             "rows": rows, "widths": _widths([0.7, 0.6, 1.3, 0.7, 0.6, 0.6, 0.9, 1.0]),
             "empty": "No approved overtime in this range."}], \
        "Only approved overtime is listed — pending or rejected requests are not paid and are left out."


def _leave(db, emps, start, end, names):
    by_id = {p.id: (u, p, b) for u, p, b in emps}
    types = {t.id: t for t in db.query(HrLeaveType).all()}
    q = db.query(HrLeaveRequest).filter(HrLeaveRequest.profile_id.in_(list(by_id) or [-1]), HrLeaveRequest.status == "approved",
                                        HrLeaveRequest.from_date <= end, HrLeaveRequest.to_date >= start)
    rows = []
    for r in sorted(q.all(), key=lambda r: (r.from_date, by_id[r.profile_id][1].employee_code or "~")):
        u, p, b = by_id[r.profile_id]
        t = types.get(r.leave_type_id)
        rows.append([p.employee_code or "", person_name(p, u), names["branch"].get(b, ""), t.name if t else "",
                     _fmt(r.from_date), _fmt(r.to_date), f"{float(r.days or 0):g}", r.request_no])
    return [{"heading": f"Approved leave ({len(rows)} requests)",
             "columns": ["Emp code", "Name", "Plant", "Leave type", "From", "To", "Days", "Request no."],
             "rows": rows, "widths": _widths([0.6, 1.3, 0.7, 0.9, 0.7, 0.7, 0.45, 0.9]),
             "empty": "No approved leave in this range."}], \
        "Days = the whole request; a request that starts before or ends after the range is still listed with all its days."


def _late(db, emps, start, end, names):
    grid = _day_grid(db, emps, start, end)
    rows = []
    for u, p, b in emps:
        for d, v in grid[p.id]:
            if v is not None and v.late_minutes:
                rows.append([_fmt(d), p.employee_code or "", person_name(p, u), names["branch"].get(b, ""),
                             fmt_time(v.check_in) or "", str(v.late_minutes)])
    rows.sort(key=lambda r: (r[0][6:] + r[0][3:5] + r[0][:2], r[1]))
    return [{"heading": f"Late check-ins ({len(rows)})", "columns": ["Date", "Emp code", "Name", "Plant", "Check-in", "Late by (min)"],
             "rows": rows, "widths": _widths([0.7, 0.6, 1.4, 0.8, 0.6, 0.6]),
             "empty": "Nobody checked in late in this range."}], \
        "Late = checked in after the shift start plus the grace time set in HR › Settings › Attendance rules."


def build_report(db: Session, report: str, *, branch_ids: set[int] | None, scope_label: str, department_id: int | None,
                 date_from: date, date_to: date, with_ot: bool, include_exited: bool, fmt: str) -> dict:
    if report not in REPORT_TYPES:
        raise HTTPException(status_code=400, detail=f"Unknown report '{report}'. Use one of: {', '.join(REPORT_TYPES)}.")
    if fmt not in FORMATS:
        raise HTTPException(status_code=400, detail="Format must be Excel, PDF or Word — pick one from the list.")
    check_range(date_from, date_to)
    emps = employees(db, branch_ids, date_from, date_to, department_id=department_id, include_exited=include_exited)
    names = {"branch": {b.id: b.name for b in db.query(Branch).all()},
             "dept": {d.id: d.name for d in db.query(Department).all()}}
    ot = with_ot and report in WITH_OT
    if report == "summary":
        sections, note = _summary(db, emps, date_from, date_to, ot, names)
    elif report == "daywise":
        sections, note = _daywise(db, emps, date_from, date_to, ot, names, fmt)
    elif report == "overtime":
        sections, note = _overtime(db, emps, date_from, date_to, names)
    elif report == "leave":
        sections, note = _leave(db, emps, date_from, date_to, names)
    else:
        sections, note = _late(db, emps, date_from, date_to, names)
    opts = ["exited employees too" if include_exited else "active employees only"]
    if report in WITH_OT:
        opts.insert(0, "attendance + overtime" if ot else "attendance only")
    return {
        "title": REPORT_TYPES[report].split(" (")[0].upper(),
        "number": f"HR-{report.upper()}-{date_from:%Y%m%d}-{date_to:%Y%m%d}",
        "intro": note, "facts": _facts(db, scope_label, date_from, date_to, opts), "sections": sections,
        "signatures": [("Prepared by (HR)", ""), ("Checked by", "")],
        "employee_count": len(emps),
    }
