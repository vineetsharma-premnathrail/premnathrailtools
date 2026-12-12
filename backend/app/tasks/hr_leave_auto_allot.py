"""Daily: allot annual leave for the new year automatically (owner, 2026-12-12).

The same as Leave › Balances › Allot year with every active leave type ticked
and pro-rating for joiners on. It runs only while the current year has no
leave balance at all, so it happens once (on 1 January, or the first day the
server is up after it) and never overwrites an allotment HR already made.
HR › Settings › Leave › "Allot annual leave automatically" switches it off."""
from __future__ import annotations

import logging

from fastapi import HTTPException

from app.db.session import SessionLocal
from app.modules.hr.models.leave import HrLeaveBalance
from app.modules.hr.services.calendar import today_ist
from app.modules.hr.services.leave import allot_year
from app.modules.hr.settings import get_setting

logger = logging.getLogger(__name__)


def auto_allot_leave_year() -> dict | None:
    db = SessionLocal()
    try:
        if not get_setting(db, "leave_auto_allot"):
            return None
        year = today_ist().year
        if db.query(HrLeaveBalance.id).filter(HrLeaveBalance.year == year).first() is not None:
            return None  # already allotted (by hand or by an earlier run)
        try:
            summary = allot_year(db, year, None, None, True)
        except HTTPException as e:  # e.g. no active leave type
            db.rollback()
            logger.error("Automatic leave allotment for %s did not run: %s", year, e.detail)
            return None
        db.commit()
        logger.info("Automatic leave allotment for %s: %s", year, summary)
        # year as text: the job monitor adds up the numbers as "rows".
        return {"year": str(year), "balances created": summary["created"], "employees": summary["employees"]}
    except Exception:
        db.rollback()
        logger.exception("Automatic leave allotment failed")
        return None
    finally:
        db.close()
