"""R&D sub-tasks (2026-12-08): the person who splits a task decides whether the sub-task's
assignee sees the main task's details (read-only summary) and which of the main task's
checklist steps go along (sent as the sub-task's own checklist)."""
import json

from app.tests.test_cov_crm_quotations_rnd import auth  # noqa: F401
from app.tests.test_cov_crm_quotations_rnd import tor_env  # noqa: F401 — fixture
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture
from app.tests.test_rnd_task_board import RND, _due
from app.tests.test_rnd_tasks_on_past_machines import _machine_task, _machines_env


def _main(client, db, m2, head, member):
    r = _machine_task(client, m2, head, member, remarks="Full GA for the 600 mm platform", checklist='["Measure", "Draw GA", "Check weld"]')
    assert r.status_code == 200
    return client.get(f"{RND}/machines/{m2.id}/tasks", headers=auth(member)).json()[0]


def _sub(client, main_id, member, other, **extra):
    data = {"title": "Draw GA", "assigned_to_id": str(other.id), "due_date": _due(1), **extra}
    r = client.post(f"{RND}/project-tasks/{main_id}/subtasks", data=data, headers=auth(member))
    assert r.status_code == 200, r.text
    return r.json()


def test_main_details_hidden_by_default(client, db, tor_env):  # noqa: F811
    head, member, other, pm, m2, m10, m77 = _machines_env(client, db)
    main = _main(client, db, m2, head, member)
    sub = _sub(client, main["id"], member, other)
    assert sub["share_main_details"] is False and sub["main_task"] is None
    detail = client.get(f"{RND}/project-tasks/{sub['id']}/detail", headers=auth(other)).json()
    assert [t["id"] for t in detail["tasks"]] == [sub["id"]]          # main task itself never shown
    assert detail["tasks"][0]["main_task"] is None


def test_shared_details_and_picked_steps(client, db, tor_env):  # noqa: F811
    head, member, other, pm, m2, m10, m77 = _machines_env(client, db)
    main = _main(client, db, m2, head, member)
    sub = _sub(client, main["id"], member, other, share_main_details="true", checklist=json.dumps(["Draw GA", "Own step"]))
    assert [c["text"] for c in sub["checklist"]] == ["Draw GA", "Own step"]
    detail = client.get(f"{RND}/project-tasks/{sub['id']}/detail", headers=auth(other)).json()
    assert [t["id"] for t in detail["tasks"]] == [sub["id"]]          # still only a summary, not the main task
    info = detail["tasks"][0]["main_task"]
    assert info["id"] == main["id"] and info["title"] == main["title"]
    assert info["remarks"] == "Full GA for the 600 mm platform" and info["due_date"] == main["due_date"]
    assert set(info) == {"id", "title", "remarks", "priority", "start_date", "due_date", "status", "assigned_to", "created_by"}


def test_giver_can_switch_sharing_off_and_on(client, db, tor_env):  # noqa: F811
    head, member, other, pm, m2, m10, m77 = _machines_env(client, db)
    main = _main(client, db, m2, head, member)
    sub = _sub(client, main["id"], member, other, share_main_details="true")
    r = client.patch(f"{RND}/project-tasks/{sub['id']}", json={"share_main_details": False}, headers=auth(member))
    assert r.status_code == 200 and r.json()["share_main_details"] is False and r.json()["main_task"] is None
    assert any("no longer shown" in (e["remarks"] or "") for e in r.json()["events"])
    r = client.patch(f"{RND}/project-tasks/{sub['id']}", json={"share_main_details": True}, headers=auth(member))
    assert r.json()["main_task"]["id"] == main["id"]
    # A main task has no main task: the flag is ignored there.
    r = client.patch(f"{RND}/project-tasks/{main['id']}", json={"share_main_details": True}, headers=auth(head))
    assert r.status_code == 200 and r.json()["share_main_details"] is False
