"""Monthly Status Report (Detailed Work Duration) — Excel, in the layout HR
knows from the biometric attendance package (owner, 2026-12-10).

One block per employee, grouped by department: a summary line, then the rows
Status / InTime / OutTime / Duration / Late By / Early By / OT / Shift with one
column per day. Every figure comes from the live time evaluation
(services/time_evaluation.py), so HR › Settings › Attendance rules apply.
"""
from __future__ import annotations

import io
from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

from app.core.reporting.xlsx import safe_cell
from app.modules.hr.services.calendar import IST

STATUS_CODES = {
    "present": "P", "absent": "A", "half_day": "½P", "on_leave": "L", "holiday": "H", "weekly_off": "WO",
    "on_duty": "OD", "work_from_home": "WFH", "unmarked": "NM",
}
LEGEND = ("P = Present · A = Absent · ½P = Half day · L = Leave · H = Holiday · WO = Weekly off · OD = On duty · "
          "WFH = Work from home · NM = Not marked · WOP / HP = worked on a weekly off / holiday")
ROW_LABELS = ("Status", "InTime", "OutTime", "Duration", "Late By", "Early By", "OT", "Shift")
_WD = ("M", "T", "W", "Th", "F", "St", "S")
_DOT = Side(style="dotted", color="808080")
_THIN = Side(style="thin", color="000000")
_LABEL_COLS = 1  # column A = row labels; days from column B


def hm(minutes: int | None, blank_zero: bool = True) -> str:
    m = int(minutes or 0)
    if blank_zero and m <= 0:
        return ""
    return f"{m // 60:02d}:{m % 60:02d}" if m < 6000 else f"{m // 60}:{m % 60:02d}"


def _status_code(ev) -> str:
    if ev.status is None:
        return ""
    code = STATUS_CODES.get(ev.status, ev.status)
    if ev.leave_pending and ev.status == "absent":
        return "A"
    if ev.status in ("present", "half_day") and ev.day_kind in ("weekly_off", "holiday"):
        return "WOP" if ev.day_kind == "weekly_off" else "HP"
    return code


def employee_summary(days, counts: dict) -> str:
    worked = sum(d.worked_minutes for d in days if d.has_punches)
    ot = sum(d.ot_minutes for d in days)
    punched = sum(1 for d in days if d.has_punches)
    late = [d.late_minutes for d in days if d.late_minutes]
    early = [d.early_minutes for d in days if d.early_minutes]
    present = counts.get("present", 0) + counts.get("on_duty", 0) + counts.get("work_from_home", 0) + 0.5 * counts.get("half_day", 0)
    present_s = f"{present:g}"
    return (f"Total Work Duration: {hm(worked - ot, False)} Hrs.  Total OT: {hm(ot, False)} Hrs.  Present: {present_s}  "
            f"Absent: {counts.get('absent', 0)}  WeeklyOff: {counts.get('weekly_off', 0)}  Holidays: {counts.get('holiday', 0)}  "
            f"LeavesTaken: {counts.get('on_leave', 0)}  LateBy Hrs: {hm(sum(late), False)}  LateBy Days: {len(late)}  "
            f"EarlyBy Hrs: {hm(sum(early), False)}  EarlyGoing Days: {len(early)}  "
            f"Total Duration (+OT): {hm(worked, False)}  Average Working Hrs: {hm(worked // punched if punched else 0, False)}")


def build_status_report(company: str, start: date, end: date, blocks: list[dict], printed: datetime | None = None) -> bytes:
    """blocks: [{department, code, name, days: [DayEval], counts: {status: n}}] in print order."""
    dates = [d.date for d in blocks[0]["days"]] if blocks else []
    if not dates:
        from app.modules.hr.services.calendar import daterange

        dates = list(daterange(start, end))
    n = len(dates)
    last_col = _LABEL_COLS + max(n, 1)
    wb = Workbook()
    ws = wb.active
    ws.title = "Status report"
    printed = printed or datetime.now(IST)

    def merged(row: int, text: str, *, size=10, bold=False, align="left", height=None):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
        c = ws.cell(row=row, column=1, value=safe_cell(text))
        c.font = Font(size=size, bold=bold)
        c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
        if height:
            ws.row_dimensions[row].height = height

    merged(1, "Monthly Status Report (Detailed Work Duration)", size=14, bold=True, align="center", height=22)
    merged(2, f"{start:%b %d %Y}  To  {end:%b %d %Y}", size=11, align="center")
    ws.cell(row=4, column=1, value="Company:").font = Font(bold=True, size=11)
    ws.cell(row=4, column=2, value=safe_cell(company)).font = Font(size=11)
    pc = ws.cell(row=4, column=last_col, value=f"Printed On : {printed:%b %d %Y %H:%M}")
    pc.alignment = Alignment(horizontal="right")
    # Days header
    r = 6
    ws.cell(row=r, column=1, value="Days").font = Font(bold=True)
    for i, d in enumerate(dates):
        c = ws.cell(row=r, column=_LABEL_COLS + 1 + i, value=f"{d.day} {_WD[d.weekday()]}")
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center")
    for col in range(1, last_col + 1):
        ws.cell(row=r, column=col).border = Border(top=_THIN, bottom=_THIN, left=_THIN, right=_THIN)
    r += 2

    dept = object()
    for b in blocks:
        if b["department"] != dept:
            dept = b["department"]
            ws.cell(row=r, column=1, value="Department:").font = Font(bold=True)
            ws.cell(row=r, column=2, value=safe_cell(dept or "No department")).font = Font(bold=True)
            r += 2
        who = f"{b['code']} : {b['name']}" if b.get("code") else b["name"]
        ws.cell(row=r, column=1, value="Employee:").font = Font(bold=True)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=min(last_col, 5))
        ws.cell(row=r, column=2, value=safe_cell(who)).font = Font(bold=True)
        r += 1
        merged(r, employee_summary(b["days"], b["counts"]), size=9, height=30)
        r += 1
        shifts: dict[str, int] = {}
        for ev in b["days"]:
            if ev.shift_code:
                shifts[ev.shift_code] = shifts.get(ev.shift_code, 0) + 1
        merged(r, "Shift Count: " + (", ".join(f"{k}:{v}" for k, v in shifts.items()) or "no shift")
               + f"   Total Shift Count: {sum(shifts.values())}", size=9)
        r += 1
        top = r
        for label in ROW_LABELS:
            ws.cell(row=r, column=1, value=label).font = Font(size=9, bold=label == "Status")
            for i, ev in enumerate(b["days"]):
                if label == "Status":
                    v = _status_code(ev)
                elif label == "InTime":
                    v = ev.check_in.astimezone(IST).strftime("%H:%M") if ev.check_in else ""
                elif label == "OutTime":
                    v = ev.check_out.astimezone(IST).strftime("%H:%M") if ev.check_out else ""
                elif label == "Duration":
                    v = hm(ev.worked_minutes if ev.has_punches else 0, False) if ev.date <= end and ev.status else ""
                elif label == "Late By":
                    v = hm(ev.late_minutes)
                elif label == "Early By":
                    v = hm(ev.early_minutes)
                elif label == "OT":
                    v = hm(ev.ot_minutes)
                else:
                    v = ev.shift_code or ""
                c = ws.cell(row=r, column=_LABEL_COLS + 1 + i, value=v)
                c.font = Font(size=9, bold=label == "Status",
                              color={"A": "C00000", "½P": "B45309"}.get(v, "000000") if label == "Status" else "000000")
                c.alignment = Alignment(horizontal="center")
            r += 1
        for rr in range(top, r):
            for col in range(1, last_col + 1):
                ws.cell(row=rr, column=col).border = Border(
                    left=_THIN if col == 1 else _DOT, right=_THIN if col == last_col else _DOT,
                    top=_THIN if rr == top else _DOT, bottom=_THIN if rr == r - 1 else _DOT)
        r += 1

    if not blocks:
        merged(r, "No employees match the filters.", size=10)
        r += 1
    r += 1
    merged(r, LEGEND, size=8)

    ws.column_dimensions["A"].width = 11
    for i in range(n):
        ws.column_dimensions[get_column_letter(_LABEL_COLS + 1 + i)].width = 6.5
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "6:6"
    ws.freeze_panes = "B7"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
