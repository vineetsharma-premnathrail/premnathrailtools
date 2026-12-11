"""GET/PUT /hr/settings and POST /hr/settings/reset/{key} — the shared
settings framework (app/core/settings_framework.py).

Reading needs the HR Settings tab (HR Permission Matrix, opt-in); editing
needs admin or an explicit `hr:settings:edit` grant (framework rule), so
ordinary employees using My HR can never change HR policy.

POST /hr/settings/sandwich-scenario — "Try a sandwich scenario": HR lays out a
few days (leave / present / holiday / weekly off) and sees what the sandwich
rule charges, with the saved policy or one picked in the tester. Nothing is saved.

POST /hr/settings/late-scenario — "Try a late-coming scenario": HR lists check-in
times for a few days and sees which day the Repeated late coming rule marks
Half day / Absent (same AttendanceRules.counts_late as real punches). Nothing is saved."""
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.settings_framework import get_def, make_settings_router
from app.db.session import get_db
from app.modules.hr.services.access import require_hr_tab
from app.modules.main.models.user import User
import app.modules.hr.settings  # noqa: F401 — registers the HR settings
from app.modules.hr.settings import get_setting

router = make_settings_router("hr", app_access_dep=require_hr_tab("settings"))

# What a day can be in the tester: (kind, morning on leave, afternoon on leave, label).
SCENARIO_STATUSES: dict[str, tuple[str, bool, bool, str]] = {
    "leave_full": ("working", True, True, "Leave (full day)"),
    "leave_first_half": ("working", True, False, "Leave (first half), worked the afternoon"),
    "leave_second_half": ("working", False, True, "Leave (second half), worked the morning"),
    "present": ("working", False, False, "Present"),
    "half_present": ("working", False, False, "Half-day present (no leave)"),
    "holiday": ("holiday", False, False, "Holiday"),
    "weekly_off": ("weekly_off", False, False, "Weekly off"),
    "holiday_worked": ("holiday", False, False, "Holiday, but worked"),
    "weekly_off_worked": ("weekly_off", False, False, "Weekly off, but worked"),
}


class ScenarioDay(BaseModel):
    label: str = Field("", max_length=30)
    status: Literal[
        "leave_full", "leave_first_half", "leave_second_half", "present", "half_present",
        "holiday", "weekly_off", "holiday_worked", "weekly_off_worked",
    ]


class ScenarioIn(BaseModel):
    days: list[ScenarioDay] = Field(..., min_length=1, max_length=31)
    scope: str | None = None
    half_day: str | None = None


@router.post("/sandwich-scenario")
async def sandwich_scenario(payload: ScenarioIn, db: Session = Depends(get_db),
                            _user: User = Depends(require_hr_tab("settings"))):
    from app.modules.hr.services.leave import SandwichDay, sandwich_charged

    specs = get_def("hr").specs
    allowed = {k: {v for v, _ in specs[k].options or []} for k in ("leave_sandwich_scope", "leave_sandwich_half_day")}
    scope = payload.scope or str(get_setting(db, "leave_sandwich_scope"))
    half = payload.half_day or str(get_setting(db, "leave_sandwich_half_day"))
    if scope not in allowed["leave_sandwich_scope"] or half not in allowed["leave_sandwich_half_day"]:
        raise HTTPException(status_code=422, detail="Pick the sandwich options from the lists in the tester.")

    cells = []
    for d in payload.days:
        kind, am, pm, _ = SCENARIO_STATUSES[d.status]
        cells.append(SandwichDay(kind, am, pm, worked=d.status.endswith("_worked")))
    charged = sandwich_charged(cells, scope, half)
    rule_on = bool(get_setting(db, "leave_sandwich_rule"))

    rows, leave_days, sandwich_days = [], 0.0, 0
    for i, (d, c) in enumerate(zip(payload.days, cells)):
        own = (0.5 if c.am != c.pm else 1.0) if (c.am or c.pm) else 0.0
        leave_days += own
        is_charged = i in charged
        sandwich_days += int(is_charged)
        rows.append({"label": d.label, "status": d.status, "status_label": SCENARIO_STATUSES[d.status][3],
                     "leave": own, "sandwich": is_charged, "counted": own + (1 if is_charged else 0)})
    if sandwich_days:
        verdict = (f"Sandwich applies: {sandwich_days} weekly off / holiday day{'s' if sandwich_days != 1 else ''} "
                   f"counted as leave. Total {leave_days + sandwich_days:g} leave day(s).")
    elif leave_days:
        verdict = f"No sandwich: only the leave itself is counted ({leave_days:g} day(s))."
    else:
        verdict = "No sandwich: there is no leave in these days, so nothing is deducted."
    return {"days": rows, "leave_days": leave_days, "sandwich_days": sandwich_days,
            "total": leave_days + sandwich_days, "verdict": verdict, "scope": scope, "half_day": half,
            "rule_on": rule_on}


class LateDay(BaseModel):
    label: str = Field("", max_length=30)
    check_in: str = Field("", max_length=5)  # HH:MM; blank = absent
    off: bool = False                         # weekly off / holiday: never counted


class LateScenarioIn(BaseModel):
    days: list[LateDay] = Field(..., min_length=1, max_length=31)
    shift_start: str = Field("09:30", max_length=5)
    grace: int | None = Field(None, ge=0, le=240)
    action: Literal["off", "half_day", "absent"] | None = None
    every: int | None = Field(None, ge=1, le=31)
    period: Literal["month", "week"] | None = None
    after: Literal["grace", "time"] | None = None
    after_time: str | None = Field(None, max_length=5)


@router.post("/late-scenario")
async def late_scenario(payload: LateScenarioIn, db: Session = Depends(get_db),
                        _user: User = Depends(require_hr_tab("settings"))):
    from dataclasses import replace
    from datetime import datetime

    from app.modules.hr.services.attendance_rules import AttendanceRules
    from app.modules.hr.settings import parse_clock

    saved = AttendanceRules.load(db)
    start = parse_clock(payload.shift_start)
    if start is None:
        raise HTTPException(status_code=422, detail=f"Shift start '{payload.shift_start}' is not a time — enter HH:MM, e.g. 09:30.")
    after_time = saved.late_count_time
    if payload.after_time:
        after_time = parse_clock(payload.after_time)
        if after_time is None:
            raise HTTPException(status_code=422, detail=f"Clock time '{payload.after_time}' is not a time — enter HH:MM, e.g. 10:00.")
    rules = replace(saved,
                    late_count_action=payload.action or saved.late_count_action,
                    late_count_days=payload.every or saved.late_count_days,
                    late_count_period=payload.period or saved.late_count_period,
                    late_count_after=payload.after or saved.late_count_after,
                    late_count_time=after_time)
    grace = payload.grace if payload.grace is not None else saved.late_grace
    action = rules.late_count_action if rules.late_count_action != "off" else "half_day"
    mark = "Absent" if action == "absent" else "Half day"

    rows, n, marked = [], 0, 0
    for i, d in enumerate(payload.days):
        if rules.late_count_period == "week" and i > 0 and d.label.strip().lower().startswith("mon"):
            n = 0  # a new week starts on Monday
        row = {"label": d.label, "late_minutes": 0, "counts": False, "count": None, "marked": False, "result": ""}
        if d.off:
            row["result"] = "Weekly off / holiday — not counted"
        elif not d.check_in.strip():
            row["result"] = "Absent — not counted"
        else:
            ci = parse_clock(d.check_in)
            if ci is None:
                raise HTTPException(status_code=422, detail=f"{d.label or f'Day {i + 1}'}: check-in '{d.check_in}' is not a time — enter HH:MM, e.g. 10:05.")
            ci_dt = datetime(2000, 1, 1, *ci)
            late = max(0, (ci[0] * 60 + ci[1]) - (start[0] * 60 + start[1]) - grace)
            row["late_minutes"] = late
            if rules.counts_late(ci_dt, late):
                n += 1
                row["counts"], row["count"] = True, n
                if n % rules.late_count_days == 0:
                    row["marked"] = True
                    marked += 1
                    row["result"] = f"Late day {n} — marked {mark}"
                else:
                    row["result"] = f"Late day {n} — no change"
            else:
                row["result"] = f"Late by {late} min — does not count for the rule" if late else "On time"
        rows.append(row)
    rule = rules.late_count_text()
    verdict = (f"{marked} day{'s' if marked != 1 else ''} marked {mark} ({rule})." if marked
               else f"No day is marked {mark} ({rule}).")
    return {"days": rows, "marked": marked, "verdict": verdict, "rule": rule, "action": action,
            "every": rules.late_count_days, "period": rules.late_count_period, "after": rules.late_count_after,
            "after_time": f"{rules.late_count_time[0]:02d}:{rules.late_count_time[1]:02d}", "grace": grace,
            "rule_on": saved.late_count_action != "off"}
