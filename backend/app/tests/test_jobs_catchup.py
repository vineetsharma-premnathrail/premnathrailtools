"""Scheduled jobs live in memory, so a deploy/restart across a run time used to lose
that run. On start, a job due in the last hour with no JobRun since then runs once."""
from datetime import datetime, timezone

import pytest
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import sessionmaker

from app.core import jobs
from app.modules.main.models.grc import JobRun
from app.modules.main.services import basis_log

NOW = datetime(2026, 11, 25, 10, 30, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _own_sessions(db):
    basis_log.SESSION_FACTORY = sessionmaker(bind=db.get_bind(), autoflush=False)
    yield
    basis_log.SESSION_FACTORY = None


def _scheduler(**cron):
    s = BackgroundScheduler(timezone="UTC")
    s.add_job(lambda: 0, CronTrigger(timezone="UTC", **cron), id="unit_hourly")
    jobs.register_func("unit_hourly", lambda: 0)
    return s


def test_last_due_time():
    assert jobs.last_due_time(CronTrigger(minute=0, timezone="UTC"), NOW) == NOW.replace(minute=0)
    assert jobs.last_due_time(CronTrigger(minute=5, timezone="UTC"), NOW) == NOW.replace(minute=5)
    assert jobs.last_due_time(CronTrigger(hour=3, minute=0, timezone="UTC"), NOW) is None


def test_missed_run_is_scheduled_once(db):
    s = _scheduler(minute=0)
    assert jobs.schedule_missed_runs(s, now=NOW) == ["unit_hourly"]
    catchup = s.get_job("unit_hourly__catchup")
    assert catchup is not None and catchup.args[0] == "unit_hourly"


def test_run_already_recorded_is_not_repeated(db):
    db.add(JobRun(job_id="unit_hourly", status="success", started_at=NOW.replace(minute=0, second=5)))
    db.commit()
    s = _scheduler(minute=0)
    assert jobs.schedule_missed_runs(s, now=NOW) == []
    assert s.get_job("unit_hourly__catchup") is None


def test_job_not_due_in_last_hour_is_left_alone(db):
    s = _scheduler(hour=3, minute=0)
    assert jobs.schedule_missed_runs(s, now=NOW) == []
