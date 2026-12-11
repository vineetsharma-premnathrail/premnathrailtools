"""HR › Settings › Attendance rules — 'Repeated late coming' (owner, 2026-12-11):
counted per week or per month, and a day can count as late only after a clock
time (e.g. the 4th day after 10:00 in a month = Half day). The late-coming
scenario tester uses the same rule."""
from datetime import date, datetime, time

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import punches as svc
from app.modules.hr.services.calendar import IST
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_cov_hr_support import HR, hdr, make_profile, make_shift, make_user, pid


def _settings(monkeypatch, **values):
    import app.modules.hr.settings as hs

    real = hs.get_setting
    monkeypatch.setattr(hs, "get_setting", lambda db, key: values[key] if key in values else real(db, key))


def _emp(db, email, code):
    u = make_user(db, email)
    make_profile(db, u, employee_code=code, shift_id=make_shift(db, "S" + code, time(9, 30), time(18, 0), grace=10).id)
    return u


def _day(db, u, d, h, m):
    for hh, mm in ((h, m), (18, 0)):
        db.add(HrPunch(user_id=u.id, profile_id=pid(db, u), punched_at=datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST),
                       direction=None, source="biometric", status="verified"))
    db.commit()
    svc.derive_days(db, {(pid(db, u), d)}, None)
    db.commit()
    db.expire_all()
    return db.query(HrAttendance).filter_by(profile_id=pid(db, u), attendance_date=d).one()


RULE = dict(att_late_count_action="half_day", att_late_count_days=4, att_late_count_after="time",
            att_late_count_after_time="10:00")


def test_week_count_after_clock_time_restarts_on_monday(db, monkeypatch):
    _settings(monkeypatch, att_late_count_period="week", **RULE)
    u = _emp(db, "late.week@premnathrail.com", "3101")
    # Mon 5 Oct 2026 … Fri 9 Oct: Tue is late (9:50) but not after 10:00, so it does not count.
    times = [(10, 5), (9, 50), (10, 5), (10, 15), (10, 20)]
    days = [date(2026, 10, 5 + i) for i in range(5)]  # Mon..Fri
    rows = [_day(db, u, d, *t) for d, t in zip(days, times)]
    # Counting days: Mon, Wed, Thu, Fri -> Fri is the 4th.
    assert [r.status for r in rows] == ["present"] * 4 + ["half_day"]
    assert "Late day 4 of the week" in rows[-1].remarks
    # Next Monday: the count starts again.
    assert _day(db, u, date(2026, 10, 12), 10, 30).status == "present"


def test_month_count_runs_across_weeks(db, monkeypatch):
    _settings(monkeypatch, att_late_count_period="month", **RULE)
    u = _emp(db, "late.month@premnathrail.com", "3102")
    days = [date(2026, 10, 8), date(2026, 10, 9), date(2026, 10, 13), date(2026, 10, 14)]  # Thu, Fri, Tue, Wed
    rows = [_day(db, u, d, 10, 10) for d in days]
    assert [r.status for r in rows] == ["present", "present", "present", "half_day"]
    assert "Late day 4 of the month" in rows[-1].remarks


def test_late_scenario_tester(client, db):
    hr = make_user(db, "late.tester@premnathrail.com", role="admin")
    body = {"days": [{"label": "Mon", "check_in": "10:05"}, {"label": "Tue", "check_in": "10:00"},
                     {"label": "Wed", "check_in": "10:10"}, {"label": "Thu", "check_in": ""},
                     {"label": "Fri", "check_in": "10:30"}, {"label": "Sat", "check_in": "10:01"},
                     {"label": "Sun", "off": True}, {"label": "Mon", "check_in": "10:20"}],
            "action": "half_day", "every": 4, "period": "month", "after": "time", "after_time": "10:00"}
    r = client.post(f"{HR}/settings/late-scenario", headers=hdr(hr), json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert [d["marked"] for d in out["days"]] == [False, False, False, False, False, True, False, False]
    assert out["marked"] == 1 and "every 4 days late after 10:00 in a month" in out["verdict"]
    # Week: the second Monday starts a new count, so nothing changes; Sat is still the 4th of week one.
    r = client.post(f"{HR}/settings/late-scenario", headers=hdr(hr), json={**body, "period": "week"})
    assert [d["count"] for d in r.json()["days"]] == [1, None, 2, None, 3, 4, None, 1]
    r = client.post(f"{HR}/settings/late-scenario", headers=hdr(hr), json={**body, "after_time": "25:00"})
    assert r.status_code == 422 and "not a time" in r.text


def test_bad_clock_time_is_refused_on_save(client, db):
    admin = make_user(db, "late.admin@premnathrail.com", role="admin")
    r = client.put(f"{HR}/settings", headers=hdr(admin), json={"values": {"att_late_count_after_time": "10.30"}})
    assert r.status_code in (400, 422), r.text
    assert "HH:MM" in r.text
    r = client.put(f"{HR}/settings", headers=hdr(admin), json={"values": {"att_late_count_after_time": "10:30", "att_late_count_period": "week"}})
    assert r.status_code == 200, r.text
