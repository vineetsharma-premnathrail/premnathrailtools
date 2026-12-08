"""2026-12-05 owner: (1) a long day 9:00 → 4:00 next morning is ONE day with
4:00 as check-out, and the next morning's 9:00 punch starts the next day;
(2) overtime is capped: optional daily cap, and the quarterly legal limit
(Factories Act s.64, default 50 h) blocks claims/approvals beyond it."""
from datetime import date, datetime, time

import pytest

from app.modules.hr.models.attendance import HrAttendance
from app.modules.hr.models.overtime import HrOvertime
from app.modules.hr.models.punch import HrPunch
from app.modules.hr.services import punches as svc
from app.modules.hr.services.calendar import IST
from app.tests.test_cov_hr_support import *  # noqa: F401,F403
from app.tests.test_hr_safety_time_eval import TE, _freeze_more, _punch, org  # noqa: F401 — fixtures


def _gate(db, user, when):
    db.add(HrPunch(user_id=user.id, profile_id=pid(db, user), punched_at=when, direction=None, source="biometric", status="verified"))
    db.commit()


def _row(db, user, d):
    db.expire_all()
    return db.query(HrAttendance).filter_by(profile_id=pid(db, user), attendance_date=d).first()


def _settings(monkeypatch, **values):
    import app.modules.hr.settings as hs

    real = hs.get_setting
    monkeypatch.setattr(hs, "get_setting", lambda db, key: values[key] if key in values else real(db, key))


@pytest.mark.parametrize("with_shift", [False, True])
def test_overnight_out_belongs_to_the_day_it_started(db, with_shift):
    emp = make_user(db, f"overnight.{int(with_shift)}@premnathrail.com")
    kw = {"shift_id": make_shift(db, f"G{int(with_shift)}", time(9, 0), time(17, 30)).id} if with_shift else {}
    make_profile(db, emp, employee_code=f"13{int(with_shift)}0", **kw)
    d1, d2 = date(2026, 10, 6), date(2026, 10, 7)
    _gate(db, emp, datetime(2026, 10, 6, 9, 0, tzinfo=IST))
    _gate(db, emp, datetime(2026, 10, 6, 14, 0, tzinfo=IST))
    _gate(db, emp, datetime(2026, 10, 7, 4, 0, tzinfo=IST))   # worked through the night
    _gate(db, emp, datetime(2026, 10, 7, 9, 5, tzinfo=IST))   # next day starts
    _gate(db, emp, datetime(2026, 10, 7, 18, 0, tzinfo=IST))
    svc.derive_days(db, {(pid(db, emp), d1), (pid(db, emp), d2)}, None)
    db.commit()
    a, b = _row(db, emp, d1), _row(db, emp, d2)
    assert a.check_in.astimezone(IST) == datetime(2026, 10, 6, 9, 0, tzinfo=IST)
    assert a.check_out.astimezone(IST) == datetime(2026, 10, 7, 4, 0, tzinfo=IST)
    assert b.check_in.astimezone(IST).strftime("%H:%M") == "09:05"
    assert b.check_out.astimezone(IST).strftime("%H:%M") == "18:00"


def test_stale_next_day_entry_from_an_overnight_out_is_removed(db):
    emp = make_user(db, "stale.overnight@premnathrail.com")
    make_profile(db, emp, employee_code="1320")
    d1, d2 = date(2026, 10, 10), date(2026, 10, 11)  # Saturday, then a Sunday with no work
    db.add(HrAttendance(user_id=emp.id, profile_id=pid(db, emp), attendance_date=d2, status="present", source="import",
                        check_in=datetime(2026, 10, 11, 3, 30, tzinfo=IST)))
    db.commit()
    _gate(db, emp, datetime(2026, 10, 10, 9, 0, tzinfo=IST))
    _gate(db, emp, datetime(2026, 10, 11, 3, 30, tzinfo=IST))
    svc.derive_days(db, {(pid(db, emp), d1), (pid(db, emp), d2)}, None)
    db.commit()
    assert _row(db, emp, d1).check_out.astimezone(IST).strftime("%H:%M") == "03:30"
    assert _row(db, emp, d2) is None


def test_day_longer_than_the_limit_is_flagged(db):
    emp = make_user(db, "too.long@premnathrail.com")
    make_profile(db, emp, employee_code="1330")
    _gate(db, emp, datetime(2026, 10, 6, 5, 10, tzinfo=IST))
    _gate(db, emp, datetime(2026, 10, 7, 4, 50, tzinfo=IST))
    svc.derive_days(db, {(pid(db, emp), date(2026, 10, 6))}, None)
    db.commit()
    assert "OUT punch is probably missing" in (_row(db, emp, date(2026, 10, 6)).remarks or "")


def test_daily_ot_cap_limits_the_counted_overtime(client, db, org, monkeypatch):
    _settings(monkeypatch, ot_daily_cap_minutes=60)
    emp = org["emp"]
    _punch(db, emp, date(2026, 10, 5), time(8, 0), time(20, 0))   # 690 worked → 150 OT, capped to 60
    r = client.post(f"{TE}/overtime/me", json={"work_date": "2026-10-05", "reason": "Dispatch"}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    assert r.json()["claimed_minutes"] == 60


def test_quarter_cap_blocks_claim_and_approval(client, db, org, monkeypatch):
    _settings(monkeypatch, ot_quarter_cap_minutes=200, ot_quarter_cap_action="block")
    emp, mgr = org["emp"], org["mgr"]
    # 100 minutes already approved this quarter (Oct–Dec).
    db.add(HrOvertime(request_no="OT-2026-9001", user_id=emp.id, profile_id=pid(db, emp), work_date=date(2026, 10, 1), computed_minutes=100,
                      claimed_minutes=100, approved_minutes=100, status="approved", source="self"))
    db.commit()
    _punch(db, emp, date(2026, 10, 5), time(8, 0), time(20, 0))   # 150 OT
    r = client.post(f"{TE}/overtime/me", json={"work_date": "2026-10-05", "reason": "Dispatch"}, headers=hdr(emp))
    assert r.status_code == 400 and "only 1.67 h (100 minutes) remain" in r.json()["detail"]
    r = client.post(f"{TE}/overtime/me", json={"work_date": "2026-10-05", "reason": "Dispatch", "claimed_minutes": 100},
                    headers=hdr(emp))
    assert r.status_code == 200, r.text
    ot = r.json()
    pend = client.get(f"{TE}/overtime/pending-for-me", headers=hdr(mgr)).json()
    assert "1.67 h of 3.33 h already approved" in pend[0]["quarter_note"]
    # Meanwhile more OT got approved: the approval is now over the limit.
    db.query(HrOvertime).filter_by(request_no="OT-2026-9001").update({"approved_minutes": 150, "claimed_minutes": 150})
    db.commit()
    r = client.post(f"{TE}/overtime/{ot['id']}/approve", json={}, headers=hdr(mgr))
    assert r.status_code == 400 and "at most 50 minutes" in r.json()["detail"]
    r = client.post(f"{TE}/overtime/{ot['id']}/approve", json={"approved_minutes": 50, "remarks": "Quarter limit"},
                    headers=hdr(mgr))
    assert r.status_code == 200 and r.json()["approved_minutes"] == 50


def test_quarter_cap_warn_mode_allows_and_records(client, db, org, monkeypatch):
    _settings(monkeypatch, ot_quarter_cap_minutes=100, ot_quarter_cap_action="warn")
    emp, mgr = org["emp"], org["mgr"]
    _punch(db, emp, date(2026, 10, 5), time(8, 0), time(20, 0))   # 150 OT > 100 limit
    r = client.post(f"{TE}/overtime/me", json={"work_date": "2026-10-05", "reason": "Dispatch"}, headers=hdr(emp))
    assert r.status_code == 200, r.text
    r = client.post(f"{TE}/overtime/{r.json()['id']}/approve", json={}, headers=hdr(mgr))
    assert r.status_code == 200, r.text
    assert r.json()["approved_minutes"] == 150 and "Over the quarterly limit" in (r.json()["decision_remarks"] or "")
