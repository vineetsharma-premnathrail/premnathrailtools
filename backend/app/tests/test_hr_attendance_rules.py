"""2026-12-10 owner: attendance rules like a biometric package's category
(HR › Settings › Attendance rules) — ignore the last IN of a missed OUT,
half day when late / early by X, every Nth late day, overtime formula,
early coming / late going counted or not, weekly off counted absent."""
from datetime import date, datetime, time

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import punches as svc
from app.modules.hr.services.attendance import day_view
from app.modules.hr.services.calendar import IST, CalendarCache
from app.modules.hr.services.time_evaluation import TimeRules, evaluate_day
from app.tests.test_cov_hr_support import *  # noqa: F401,F403


def _settings(monkeypatch, **values):
    import app.modules.hr.settings as hs

    real = hs.get_setting
    monkeypatch.setattr(hs, "get_setting", lambda db, key: values[key] if key in values else real(db, key))


def _emp(db, email, code, shift=True):
    u = make_user(db, email)
    kw = {"shift_id": make_shift(db, "S" + code, time(9, 0), time(17, 30), grace=10).id} if shift else {}
    make_profile(db, u, employee_code=code, **kw)
    return u


def _punch(db, u, d, h, m, direction=None):
    db.add(HrPunch(user_id=u.id, profile_id=pid(db, u), punched_at=datetime(d.year, d.month, d.day, h, m, tzinfo=IST),
                   direction=direction, source="biometric", status="verified"))
    db.commit()


def _derive(db, u, *days):
    svc.derive_days(db, {(pid(db, u), d) for d in days}, None)
    db.commit()
    db.expire_all()


def _row(db, u, d):
    return db.query(HrAttendance).filter_by(profile_id=pid(db, u), attendance_date=d).one()


D = date(2026, 10, 6)  # a past Tuesday


def test_last_in_punch_ignored_when_out_is_missed(db, monkeypatch):
    u = _emp(db, "rule.lastin@premnathrail.com", "2101")
    _punch(db, u, D, 9, 0, "in")
    _punch(db, u, D, 13, 0, "out")
    _punch(db, u, D, 13, 30, "in")
    _derive(db, u, D)
    assert _row(db, u, D).check_out.astimezone(IST).strftime("%H:%M") == "13:30"  # off: last punch = OUT
    _settings(monkeypatch, att_ignore_last_in_punch=True)
    _derive(db, u, D)
    row = _row(db, u, D)
    assert row.check_out.astimezone(IST).strftime("%H:%M") == "13:00"
    assert "Last IN punch at 13:30 ignored" in row.remarks


def test_half_day_when_late_by(db, monkeypatch):
    u = _emp(db, "rule.late@premnathrail.com", "2102")
    _punch(db, u, D, 10, 30)
    _punch(db, u, D, 19, 0)
    _derive(db, u, D)
    assert _row(db, u, D).status == "present"
    _settings(monkeypatch, att_half_day_late_by_minutes=60)
    _derive(db, u, D)
    row = _row(db, u, D)
    assert row.status == "half_day" and "Late by 80 min" in row.remarks  # 90 min late − 10 min grace


def test_every_third_late_day_is_half_day(db, monkeypatch):
    _settings(monkeypatch, att_late_count_action="half_day", att_late_count_days=3)
    u = _emp(db, "rule.count@premnathrail.com", "2103")
    days = [date(2026, 10, 6), date(2026, 10, 7), date(2026, 10, 8)]
    for d in days:
        _punch(db, u, d, 9, 30)
        _punch(db, u, d, 18, 0)
        _derive(db, u, d)
    assert [_row(db, u, d).status for d in days] == ["present", "present", "half_day"]
    assert "Late day 3 of the month" in _row(db, u, days[2]).remarks


def test_grace_from_settings(db, monkeypatch):
    _settings(monkeypatch, att_grace_from="setting", att_late_grace_minutes=30, att_half_day_late_by_minutes=1)
    u = _emp(db, "rule.grace@premnathrail.com", "2104")
    _punch(db, u, D, 9, 25)  # 25 min late: inside the 30 min grace, though the shift's own grace is 10
    _punch(db, u, D, 18, 0)
    _derive(db, u, D)
    assert _row(db, u, D).status == "present"


def _eval(db, u, rules, ci=(9, 0), co=(19, 0)):
    row = HrAttendance(profile_id=pid(db, u), attendance_date=D, status="present",
                       check_in=datetime(2026, 10, 6, *ci, tzinfo=IST), check_out=datetime(2026, 10, 6, *co, tzinfo=IST))
    shift = CalendarCache(db).shift(db.get(HrEmployeeProfile, pid(db, u)).shift_id)
    return evaluate_day(D, "present", "working", row, shift, rules, date(2026, 12, 10))


def test_overtime_formulas_and_late_going(db, monkeypatch):
    u = _emp(db, "rule.ot@premnathrail.com", "2105")
    # 09:00–19:00 = 600 − 30 rest = 570 worked; shift 09:00–17:30 = 480 planned.
    assert _eval(db, u, TimeRules.load(db)).ot_daily_minutes == 30                 # Factories Act: beyond 9 h
    _settings(monkeypatch, ot_formula="total_minus_shift")
    assert _eval(db, u, TimeRules.load(db)).ot_daily_minutes == 90
    _settings(monkeypatch, ot_formula="early_plus_late")
    assert _eval(db, u, TimeRules.load(db), ci=(8, 30)).ot_daily_minutes == 120     # 30 early + 90 late
    _settings(monkeypatch, ot_formula="total_minus_shift", att_count_late_going=False)
    ev = _eval(db, u, TimeRules.load(db))
    assert ev.worked_minutes == 480 and ev.ot_daily_minutes == 0                     # stops at the shift end


def test_weekly_off_counted_absent_when_absent_both_sides(db, monkeypatch):
    u = _emp(db, "rule.wo@premnathrail.com", "2106", shift=False)
    sat, sun, mon = date(2026, 10, 10), date(2026, 10, 11), date(2026, 10, 12)
    for d in (sat, mon):
        db.add(HrAttendance(profile_id=pid(db, u), user_id=u.id, attendance_date=d, status="absent", source="manual"))
    db.commit()
    prof = db.get(HrEmployeeProfile, pid(db, u))
    cache = CalendarCache(db)
    ctx = cache.context(None, prof)
    assert day_view(cache, ctx, sun, None, date(2026, 12, 10)).status == "weekly_off"
    _settings(monkeypatch, att_off_day_absent="both")
    cache = CalendarCache(db)
    v = day_view(cache, ctx, sun, None, date(2026, 12, 10))
    assert v.status == "absent" and "Weekly off counted as absent" in v.remarks
    # Present on Monday: not both sides any more.
    db.query(HrAttendance).filter_by(profile_id=pid(db, u), attendance_date=mon).update({"status": "present"})
    db.commit()
    assert day_view(CalendarCache(db), ctx, sun, None, date(2026, 12, 10)).status == "weekly_off"


def test_monthly_status_report_xlsx(client, db, monkeypatch):
    import io

    from openpyxl import load_workbook

    from app.tests.test_hr_safety_time_eval import HR_ATT, TE, _punch as _row_punch

    plant = make_branch(db, "P9", "Mon-Sat")
    sh = make_shift(db, "FS", time(9, 0), time(17, 30), grace=10)
    hr = make_user(db, "sr.hr@premnathrail.com", apps=())
    hr.granular_permissions = list(HR_ATT)
    emp = make_user(db, "sr.emp@premnathrail.com", branch_id=plant.id)
    make_profile(db, emp, shift_id=sh.id, branch_id=plant.id, employee_code="2")
    db.commit()
    _row_punch(db, emp, date(2026, 10, 6), time(9, 42), time(18, 2))
    _row_punch(db, emp, date(2026, 10, 7), time(9, 55), time(18, 2))
    r = client.get(f"{TE}/status-report", params={"from_date": "2026-10-05", "to_date": "2026-10-11"}, headers=hdr(hr))
    assert r.status_code == 200, r.text
    ws = load_workbook(io.BytesIO(r.content)).active
    cells = [[c.value for c in row] for row in ws.iter_rows()]
    flat = [v for row in cells for v in row if v is not None]
    assert "Monthly Status Report (Detailed Work Duration)" in flat
    assert "2 : " + emp.name in flat or any(str(v).startswith("2 : ") for v in flat)
    status = next(row for row in cells if row[0] == "Status")
    assert status[1:8] == ["NM", "P", "P", "NM", "NM", "NM", "WO"]
    late = next(row for row in cells if row[0] == "Late By")
    assert late[3] == "00:45"   # 09:55 − 09:00 − 10 min grace
    bad = client.get(f"{TE}/status-report", params={"from_date": "2026-10-05", "to_date": "2026-12-30"}, headers=hdr(hr))
    assert bad.status_code == 400 and "62 days" in bad.json()["detail"]
