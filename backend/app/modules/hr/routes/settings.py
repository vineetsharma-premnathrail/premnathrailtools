"""GET/PUT /hr/settings and POST /hr/settings/reset/{key} — the shared
settings framework (app/core/settings_framework.py).

Reading needs the HR Settings tab (HR Permission Matrix, opt-in); editing
needs admin or an explicit `hr:settings:edit` grant (framework rule), so
ordinary employees using My HR can never change HR policy.

POST /hr/settings/sandwich-scenario — "Try a sandwich scenario": HR lays out a
few days (leave / present / holiday / weekly off) and sees what the sandwich
rule charges, with the saved policy or one picked in the tester. Nothing is saved."""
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
