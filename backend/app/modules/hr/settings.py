"""HR → Settings on the shared settings framework
(app/core/settings_framework.py). Only the values HR code reads."""
from app.core.settings_framework import ModuleSettingsDef, SettingSpec, register_module_settings, get_setting as _get

HR_SETTING_GROUPS = {
    "leave": "Leave",
    "time": "Time evaluation & overtime",
}

_SPECS = [
    SettingSpec("leave_sandwich_rule", "leave", "Sandwich rule", "bool", False,
                help="On: weekly offs and plant holidays that fall between two leave days are counted as leave — "
                     "inside one request, and also between two separate requests (Saturday leave + Sunday off + Monday "
                     "leave = 3 days; Friday leave + Saturday holiday + Sunday off + Monday leave = 4 days). The days "
                     "are charged to the later request. A day in the gap the employee actually worked breaks the "
                     "sandwich. Off: only working days are charged. Applies to new requests and to pending requests "
                     "when they are approved."),
    SettingSpec("leave_sandwich_scope", "leave", "Sandwich rule: which off days count", "select", "both_sides",
                options=[("both_sides", "Only between two leaves (Sat leave + Sun off + Mon leave)"),
                         ("flanked", "Also a leave between non-working days (Fri holiday + Sat leave + Sun off)"),
                         ("either_side", "Any weekly off / holiday next to a leave")],
                help="Used only when the Sandwich rule is on. 'Only between two leaves': Saturday leave + Sunday off + "
                     "Monday leave = 3 days; Friday leave + Saturday holiday + Sunday off + Monday leave = 4 days. "
                     "'Also a leave between non-working days': in addition, Friday holiday + Saturday leave + Sunday "
                     "off = 3 days. 'Any off day next to a leave': Saturday leave + Sunday off = 2 days. Present and "
                     "half-day-present days never bring off days in — only leave does. Try it below in 'Try a "
                     "sandwich scenario'."),
    SettingSpec("leave_sandwich_half_day", "leave", "Sandwich rule: half-day leave", "select", "adjacent_half",
                options=[("adjacent_half", "Counts when it is the half next to the off days"),
                         ("any_half", "Any half day counts"),
                         ("full_only", "Only full-day leave counts")],
                help="Used only when the Sandwich rule is on. 'Next to the off days': Friday second-half leave + "
                     "Saturday holiday + Sunday off + Monday first-half (or full) leave = the weekend is charged; a "
                     "Friday first-half leave is not (they worked Friday afternoon). 'Any half day': every half day "
                     "counts. 'Only full-day': a half day on either side means no sandwich."),
    # Time evaluation (services/time_evaluation.py). Defaults = Factories Act 1948.
    SettingSpec("ot_daily_threshold_minutes", "time", "Overtime after (time worked in a day)", "int", 540, min=60, max=1440, unit="minutes",
                help="Factories Act s.59: work beyond 9 hours in a day is overtime, paid at twice the "
                     "ordinary rate by payroll (ADP). Only change this if a state rule or settlement says otherwise."),
    SettingSpec("ot_weekly_threshold_minutes", "time", "Overtime after (time worked in a week)", "int", 2880, min=60, max=10080, unit="minutes",
                help="Factories Act s.59: work beyond 48 hours in a week (Monday–Sunday) is overtime even "
                     "when no single day passed the daily limit. The larger of the two is used, never both."),
    SettingSpec("ot_minimum_minutes", "time", "Ignore overtime below (per day)", "int", 15, min=0, max=240, unit="minutes",
                help="A day's overtime shorter than this is not counted (e.g. a few minutes of late punching out)."),
    SettingSpec("rest_interval_minutes", "time", "Rest interval deducted", "int", 30, min=0, max=120, unit="minutes",
                help="Factories Act s.55: a rest interval of at least 30 minutes after 5 hours of work. It is deducted "
                     "from the time between check-in and check-out when that time is more than 5 hours, so worked hours "
                     "exclude the break."),
    SettingSpec("standard_day_minutes", "time", "Planned working time for an employee without a shift", "int", 480, min=60, max=720, unit="minutes",
                help="Used for short-hours when the employee has no shift in their HR profile (normally 8 h)."),
    # Biometric punch evaluation (services/punches.py).
    SettingSpec("punch_full_day_minutes", "time", "Punches: full day from (time worked)", "int", 360, min=60, max=720, unit="minutes",
                help="When attendance is built from biometric punches, a day with at least this much worked time "
                     "(first IN to last OUT, minus the rest interval) is Present."),
    SettingSpec("punch_half_day_minutes", "time", "Punches: half day from (time worked)", "int", 240, min=30, max=600, unit="minutes",
                help="Below the full-day time but at least this much = Half day. Less than this = Absent (the punches "
                     "stay on record and the day is listed as an exception for HR to check)."),
    SettingSpec("punch_duplicate_window_minutes", "time", "Punches: ignore repeats within", "int", 2, min=0, max=30, unit="minutes",
                help="Two punches of the same employee closer than this are one swipe pressed twice; the second is "
                     "listed as a duplicate and ignored."),
    SettingSpec("punch_day_start_hour", "time", "Punches: a new day starts at (hour, employees without a shift)", "int", 5,
                min=0, max=12,
                help="For an employee without a shift, punches before this hour belong to the previous day. With 5, a "
                     "day worked from 9:00 to 4:00 the next morning is one day with 4:00 as check-out, and a 9:00 punch "
                     "the next morning starts the next day. Use 0 to keep the calendar day (midnight to midnight)."),
    SettingSpec("punch_early_in_minutes", "time", "Punches: a shift day starts this long before the shift", "int", 240,
                min=30, max=720, unit="minutes",
                help="For an employee with a shift, the day begins this long before the shift start and runs "
                     "until the next day begins. With a 9:00 shift and 4 h, punches from 5:00 count for that day; a "
                     "punch at 4:00 the next morning is still that day's check-out."),
    SettingSpec("punch_max_day_minutes", "time", "Punches: flag a day longer than (first to last punch)", "int", 1200,
                min=600, max=1440, unit="minutes",
                help="If the first and last punch of a day are further apart than this (default 20 h), the day is "
                     "listed as an exception: an OUT punch was probably missed. The day is still built; HR checks it."),
    # Overtime caps (Factories Act s.64/65 + state rules).
    SettingSpec("ot_daily_cap_minutes", "time", "Most overtime counted in one day (0 = no limit)", "int", 0,
                min=0, max=960, unit="minutes",
                help="Overtime above this in a single day is not counted or claimable; the day shows a note. Factories "
                     "Act s.54/56: work in a day is limited (normally 9 h, spread-over 10.5 h; state exemptions allow "
                     "more), so e.g. 3 h caps overtime at 3 hours a day. 0 = no daily limit."),
    SettingSpec("ot_quarter_cap_minutes", "time", "Most overtime in a quarter (0 = no limit)", "int", 3000,
                min=0, max=20000, unit="minutes",
                help="Legal limit on overtime per quarter (Jan–Mar, Apr–Jun, Jul–Sep, Oct–Dec). Factories Act s.64 "
                     "rules: 50 hours; several states allow more (e.g. 75, 115, 125 or 144 hours) — "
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
