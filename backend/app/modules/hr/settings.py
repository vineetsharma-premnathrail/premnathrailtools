"""HR → Settings on the shared settings framework
(app/core/settings_framework.py). Only the values HR code reads."""
from app.core.settings_framework import ModuleSettingsDef, SettingSpec, register_module_settings, get_setting as _get

HR_SETTING_GROUPS = {
    "leave": "Leave",
    "time": "Time evaluation & overtime",
}

_SPECS = [
    SettingSpec("leave_sandwich_rule", "leave", "Sandwich rule", "bool", False,
                help="On: weekly offs and plant holidays that fall between two leave days of the same request are "
                     "counted as leave (e.g. Friday + Monday leave on a Mon–Fri plant = 4 days). Off: only working "
                     "days are charged; offs and holidays inside a leave are free. Applies to new requests and to "
                     "pending requests when they are approved."),
    # Time evaluation (services/time_evaluation.py). Defaults = Factories Act 1948.
    SettingSpec("ot_daily_threshold_minutes", "time", "Overtime after (minutes worked in a day)", "int", 540, min=60, max=1440,
                help="Factories Act s.59: work beyond 9 hours (540 minutes) in a day is overtime, paid at twice the "
                     "ordinary rate by payroll (ADP). Only change this if a state rule or settlement says otherwise."),
    SettingSpec("ot_weekly_threshold_minutes", "time", "Overtime after (minutes worked in a week)", "int", 2880, min=60, max=10080,
                help="Factories Act s.59: work beyond 48 hours (2,880 minutes) in a week (Monday–Sunday) is overtime even "
                     "when no single day passed the daily limit. The larger of the two is used, never both."),
    SettingSpec("ot_minimum_minutes", "time", "Ignore overtime below (minutes per day)", "int", 15, min=0, max=240,
                help="A day's overtime shorter than this is not counted (e.g. a few minutes of late punching out)."),
    SettingSpec("rest_interval_minutes", "time", "Rest interval deducted (minutes)", "int", 30, min=0, max=120,
                help="Factories Act s.55: a rest interval of at least 30 minutes after 5 hours of work. It is deducted "
                     "from the time between check-in and check-out when that time is more than 5 hours, so worked hours "
                     "exclude the break."),
    SettingSpec("standard_day_minutes", "time", "Planned minutes for an employee without a shift", "int", 480, min=60, max=720,
                help="Used for short-hours when the employee has no shift in their HR profile (8 hours = 480)."),
    # Biometric punch evaluation (services/punches.py).
    SettingSpec("punch_full_day_minutes", "time", "Punches: full day from (minutes worked)", "int", 360, min=60, max=720,
                help="When attendance is built from biometric punches, a day with at least this many worked minutes "
                     "(first IN to last OUT, minus the rest interval) is Present."),
    SettingSpec("punch_half_day_minutes", "time", "Punches: half day from (minutes worked)", "int", 240, min=30, max=600,
                help="Below the full-day minutes but at least this many = Half day. Less than this = Absent (the punches "
                     "stay on record and the day is listed as an exception for HR to check)."),
    SettingSpec("punch_duplicate_window_minutes", "time", "Punches: ignore repeats within (minutes)", "int", 2, min=0, max=30,
                help="Two punches of the same employee closer than this are one swipe pressed twice; the second is "
                     "listed as a duplicate and ignored."),
    SettingSpec("punch_day_start_hour", "time", "Punches: a new day starts at (hour, employees without a shift)", "int", 5,
                min=0, max=12,
                help="For an employee without a shift, punches before this hour belong to the previous day. With 5, a "
                     "day worked from 9:00 to 4:00 the next morning is one day with 4:00 as check-out, and a 9:00 punch "
                     "the next morning starts the next day. Use 0 to keep the calendar day (midnight to midnight)."),
    SettingSpec("punch_early_in_minutes", "time", "Punches: a shift day starts this long before the shift (minutes)", "int", 240,
                min=30, max=720,
                help="For an employee with a shift, the day begins this many minutes before the shift start and runs "
                     "until the next day begins. With a 9:00 shift and 240, punches from 5:00 count for that day; a "
                     "punch at 4:00 the next morning is still that day's check-out."),
    SettingSpec("punch_max_day_minutes", "time", "Punches: flag a day longer than (minutes, first to last punch)", "int", 1200,
                min=600, max=1440,
                help="If the first and last punch of a day are further apart than this (20 hours = 1200), the day is "
                     "listed as an exception: an OUT punch was probably missed. The day is still built; HR checks it."),
    # Overtime caps (Factories Act s.64/65 + state rules).
    SettingSpec("ot_daily_cap_minutes", "time", "Most overtime counted in one day (minutes, 0 = no limit)", "int", 0,
                min=0, max=960,
                help="Overtime above this in a single day is not counted or claimable; the day shows a note. Factories "
                     "Act s.54/56: work in a day is limited (normally 9 h, spread-over 10.5 h; state exemptions allow "
                     "more), so e.g. 180 caps overtime at 3 hours a day. 0 = no daily limit."),
    SettingSpec("ot_quarter_cap_minutes", "time", "Most overtime in a quarter (minutes, 0 = no limit)", "int", 3000,
                min=0, max=20000,
                help="Legal limit on overtime per quarter (Jan–Mar, Apr–Jun, Jul–Sep, Oct–Dec). Factories Act s.64 "
                     "rules: 50 hours = 3000 minutes; several states allow more (e.g. 75, 115, 125 or 144 hours) — "
                     "set your state's figure. Counts approved overtime, plus pending claims when a new claim is made."),
    SettingSpec("ot_quarter_cap_action", "time", "When the quarterly limit is reached", "select", "block",
                options=[("block", "Block — no overtime beyond the limit can be claimed or approved"),
                         ("warn", "Warn only — allow it, but show and record a warning")],
                help="Block: claims and approvals beyond the remaining quarterly overtime are refused with the hours "
                     "left. Warn: they go through, the approver sees the warning and the audit log records it."),
]

register_module_settings(ModuleSettingsDef(
    module_key="hr", label="HR & Administration",
    specs={s.key: s for s in _SPECS}, groups=HR_SETTING_GROUPS,
))


def get_setting(db, key: str):
    return _get(db, "hr", key)
