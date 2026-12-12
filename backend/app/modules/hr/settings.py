"""HR → Settings on the shared settings framework
(app/core/settings_framework.py). Only the values HR code reads."""
from app.core.settings_framework import ModuleSettingsDef, SettingSpec, register_module_settings, get_setting as _get

HR_SETTING_GROUPS = {
    "leave": "Leave",
    "time": "Time evaluation & overtime",
    "attendance": "Attendance rules",
}

_SPECS = [
    SettingSpec("leave_auto_allot", "leave", "Allot annual leave automatically on 1 January", "bool", True,
                help="On: when a new year starts, every active employee gets each active leave type's annual quota "
                     "(pro-rated for people who join during the year) and carry-forward balances are brought forward — "
                     "the same as Leave › Balances › Allot year with all types ticked. It runs once, only if nothing "
                     "has been allotted for that year yet; if the server was down on 1 January it runs the next day. "
                     "Off: HR allots the year by hand with Allot year."),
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
    # Attendance rules (services/attendance_rules.py). Defaults = behaviour before these settings.
    SettingSpec("ot_formula", "attendance", "Overtime formula", "select", "statutory",
                options=[("statutory", "Factories Act — beyond 9 h a day or 48 h a week"),
                         ("total_minus_shift", "Total time worked − shift hours"),
                         ("late_going", "Late going only (time after the shift ends)"),
                         ("early_plus_late", "Early coming + late going")],
                help="How a day's overtime is worked out from the punches. 'Factories Act': work beyond the daily or "
                     "weekly limit above. 'Total − shift hours': e.g. 10 h worked on an 8 h shift = 2 h. 'Late going': "
                     "only the time after the shift end counts. 'Early coming + late going': time before the shift start "
                     "plus time after the shift end. On a weekly off or holiday all time worked is overtime. The "
                     "minimum and the daily / quarterly limits above still apply."),
    SettingSpec("att_grace_from", "attendance", "Grace time taken from", "select", "shift",
                options=[("shift", "Each shift's own grace time (HR › Masters › Shifts)"),
                         ("setting", "The two values below, for every shift")],
                help="Grace = minutes after the shift start that are not counted as late, and before the shift end "
                     "that are not counted as early going."),
    SettingSpec("att_late_grace_minutes", "attendance", "Grace time for late coming", "int", 15, min=0, max=240, unit="minutes",
                help="Used only when 'Grace time taken from' is 'The two values below'. Checking in within this "
                     "time after the shift start is not late."),
    SettingSpec("att_early_grace_minutes", "attendance", "Grace time for early going", "int", 15, min=0, max=240, unit="minutes",
                help="Used only when 'Grace time taken from' is 'The two values below'. Checking out within this "
                     "time before the shift end is not early going."),
    SettingSpec("att_count_early_coming", "attendance", "Count time before the shift start (early coming)", "bool", True,
                help="On: worked time starts at the check-in, even when it is before the shift start. Off: worked "
                     "time starts at the shift start (coming early adds nothing). Employees without a shift always "
                     "count from the check-in."),
    SettingSpec("att_count_late_going", "attendance", "Count time after the shift end (late going)", "bool", True,
                help="On: worked time runs to the check-out, even when it is after the shift end. Off: worked time "
                     "stops at the shift end, so staying late adds no hours and no overtime."),
    SettingSpec("att_ignore_last_in_punch", "attendance", "Ignore the last IN punch when the OUT punch is missed", "bool", False,
                help="When a day has an odd number of punches and the last one is an IN (e.g. IN 9:00, OUT 13:00, "
                     "IN 13:30 and no OUT), that last IN is ignored and the check-out is the punch before it. Off: "
                     "the last punch is always the check-out. The day still shows an exception for HR to check."),
    SettingSpec("att_half_day_late_by_minutes", "attendance", "Mark half day if late by (0 = off)", "int", 0, min=0, max=600, unit="minutes",
                help="A day built from punches is marked Half day when the check-in is this late or more (after the "
                     "grace time). 0 = never."),
    SettingSpec("att_half_day_early_by_minutes", "attendance", "Mark half day if early going by (0 = off)", "int", 0, min=0, max=600, unit="minutes",
                help="A day built from punches is marked Half day when the check-out is this early or more (after the "
                     "grace time). 0 = never."),
    SettingSpec("att_late_count_action", "attendance", "Repeated late coming", "select", "off",
                options=[("off", "No action (rule off)"), ("half_day", "Mark Half day"), ("absent", "Mark Absent")],
                help="Every time the number of late days in the period below (week or month) reaches a multiple of the "
                     "number below, that day is marked Half day or Absent. Example: 4 days, a month, late after 10:00 — "
                     "the 4th, 8th and 12th day of the month the employee checks in after 10:00 becomes Half day. "
                     "Try it below in 'Try a late-coming scenario'."),
    SettingSpec("att_late_count_days", "attendance", "Repeated late coming: every (late days)", "int", 3, min=1, max=31,
                help="Used with 'Repeated late coming'. 4 = the 4th, 8th, 12th… late day of the period."),
    SettingSpec("att_late_count_period", "attendance", "Repeated late coming: counted per", "select", "month",
                options=[("month", "Calendar month (count restarts on the 1st)"),
                         ("week", "Week, Monday to Sunday (count restarts every Monday)")],
                help="Used with 'Repeated late coming'. The late days are counted inside this period only."),
    SettingSpec("att_late_count_after", "attendance", "Repeated late coming: a day counts as late when", "select", "grace",
                options=[("grace", "Check-in is after the shift start + grace time"),
                         ("time", "Check-in is after the clock time below")],
                help="Used with 'Repeated late coming'. 'After the clock time': e.g. 10:00 — a check-in at 10:01 counts, "
                     "10:00 does not. Late coming within that time is still shown as late, it just does not count here."),
    SettingSpec("att_late_count_after_time", "attendance", "Repeated late coming: clock time (HH:MM, 24-hour)", "text", "10:00",
                help="Used when a day counts as late 'after the clock time'. 24-hour time, e.g. 10:00 or 09:45."),
    SettingSpec("att_off_day_absent", "attendance", "Weekly off and holiday counted absent", "select", "off",
                options=[("off", "Never"),
                         ("both", "If absent on the working day before AND after"),
                         ("either", "If absent on the working day before OR after"),
                         ("prefix", "If absent on the working day before"),
                         ("suffix", "If absent on the working day after")],
                help="A weekly off or plant holiday is shown and counted as Absent when the employee was absent on the "
                     "nearest working day before and / or after it. A past working day with no attendance at all "
                     "counts as absent (from the joining date on); a day still to come does not. Leave days never count as absent (see the "
                     "Sandwich rule under Leave for leave)."),
]

def parse_clock(text) -> tuple[int, int] | None:
    """'10:00' / '9:45' → (10, 0) / (9, 45); None when it is not a 24-hour HH:MM time."""
    parts = str(text or "").strip().split(":")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        return None
    h, m = int(parts[0]), int(parts[1])
    return (h, m) if 0 <= h <= 23 and 0 <= m <= 59 else None


def _cross_validate(values: dict) -> None:
    if parse_clock(values.get("att_late_count_after_time")) is None:
        raise ValueError(f"Repeated late coming: clock time '{values.get('att_late_count_after_time')}' is not a time — "
                         "enter it as HH:MM in 24-hour form, e.g. 10:00 or 09:45.")


register_module_settings(ModuleSettingsDef(
    module_key="hr", label="HR & Administration",
    specs={s.key: s for s in _SPECS}, groups=HR_SETTING_GROUPS, cross_validate=_cross_validate,
))


def get_setting(db, key: str):
    return _get(db, "hr", key)
