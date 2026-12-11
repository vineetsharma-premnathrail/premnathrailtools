"""2026-12-05 owner: a task's files can be deleted and replaced - by whoever
uploaded the file, the person who gave the task, the R&D head or admin."""
import pytest

from app.core.config import settings
from app.modules.crm.models.document import CrmDocument
from app.modules.rnd.routes import requirement_work as work_routes
from app.tests.test_cov_crm_quotations_rnd import auth, tor_env  # noqa: F401 — fixture
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture
from app.tests.test_rnd_requirement_work import WORK, _new_task, _setup


@pytest.fixture
def files(monkeypatch):
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site-1")

    async def fake_upload(site, path, f):
        data = await f.read()
        return {"name": f.filename, "path": f"{path}/{f.filename}", "webUrl": "https://sp/x", "size": len(data)}
    monkeypatch.setattr(work_routes, "upload_file_to_sharepoint", fake_upload)


def _task_files(client, inq, who):
    t = client.get(f"{WORK}/inquiry/{inq.id}/tasks", headers=auth(who)).json()[0]
    return t["brief_documents"] + t["work_documents"]


def test_task_file_replace_and_delete(client, db, tor_env, files):
    bd, head, eng, other, inq = _setup(client, db)
    task = _new_task(client, inq, head, eng).json()
    r = client.post(f"{WORK}/tasks/{task['id']}/update", data={"remarks": "First drawing"},
                    files={"files": ("ga-r0.pdf", b"%PDF r0", "application/pdf")}, headers=auth(eng))
    assert r.status_code == 200, r.text
    doc = next(d for d in _task_files(client, inq, eng) if d["name"] == "ga-r0.pdf")
    assert doc["uploaded_by_id"] == eng.id

    # Someone who neither uploaded it nor gave the task can't touch it.
    r = client.delete(f"{WORK}/task-documents/{doc['id']}", headers=auth(other))
    assert r.status_code == 403

    # The uploader replaces it: same record, new file.
    r = client.post(f"{WORK}/task-documents/{doc['id']}/replace",
                    files={"file": ("ga-r1.pdf", b"%PDF r1 longer", "application/pdf")}, headers=auth(eng))
    assert r.status_code == 200, r.text
    assert r.json()["id"] == doc["id"] and r.json()["name"] == "ga-r1.pdf"
    assert [d["name"] for d in _task_files(client, inq, eng)] == ["ga-r1.pdf"]

    # The person who gave the task deletes it.
    r = client.delete(f"{WORK}/task-documents/{doc['id']}", headers=auth(head))
    assert r.status_code == 200, r.text
    assert _task_files(client, inq, eng) == []
    db.expire_all()
    assert db.get(CrmDocument, doc["id"]).is_deleted is True
    assert client.delete(f"{WORK}/task-documents/{doc['id']}", headers=auth(head)).status_code == 404


def test_completed_task_files_are_locked_until_reopened(client, db, tor_env, files):
    """Owner, 2026-12-10: once a task is completed nobody replaces or deletes its files — reopen it first."""
    from app.modules.rnd.models.requirement_work import RndRequirementTask
    bd, head, eng, other, inq = _setup(client, db)
    task = _new_task(client, inq, head, eng).json()
    r = client.post(f"{WORK}/tasks/{task['id']}/update", data={"remarks": "Drawing"},
                    files={"files": ("ga.pdf", b"%PDF r0", "application/pdf")}, headers=auth(eng))
    assert r.status_code == 200, r.text
    doc = next(d for d in _task_files(client, inq, eng) if d["name"] == "ga.pdf")
    t = db.get(RndRequirementTask, task["id"])
    t.status = "closed"
    db.commit()
    for who in (eng, head):
        r = client.delete(f"{WORK}/task-documents/{doc['id']}", headers=auth(who))
        assert r.status_code == 409 and "reopen" in r.json()["detail"]
        r = client.post(f"{WORK}/documents/{doc['id']}/replace", files={"file": ("x.pdf", b"%PDF x", "application/pdf")}, headers=auth(who))
        assert r.status_code == 409
    listed = next(d for d in client.get(f"{WORK}/inquiry/{inq.id}/all-documents", headers=auth(head)).json() if d["id"] == doc["id"])
    assert listed["can_replace"] is False and listed["can_delete"] is False and listed["task_closed"] is True
    # Reopened → the file can be deleted again (through the Documents tab route too).
    t.status = "open"
    db.commit()
    assert client.delete(f"{WORK}/documents/{doc['id']}", headers=auth(head)).status_code == 200


def test_reports_to_manager_hears_when_their_person_gets_a_task(client, db, tor_env):
    from app.modules.main.models.notification import Notification

    bd, head, eng, other, inq = _setup(client, db)
    eng.reporting_manager_id = other.id  # Organization › Department › Reports to
    db.commit()
    assert _new_task(client, inq, head, eng).status_code == 200
    got = db.query(Notification).filter(Notification.user_id == other.id,
                                        Notification.notification_type == "rnd_task_assigned_manager").all()
    assert len(got) == 1 and "reports to you" in got[0].title
    # The assigner is never told about their own action.
    eng.reporting_manager_id = head.id
    db.commit()
    assert _new_task(client, inq, head, eng).status_code == 200
    assert db.query(Notification).filter(Notification.user_id == head.id,
                                         Notification.notification_type == "rnd_task_assigned_manager").count() == 0
