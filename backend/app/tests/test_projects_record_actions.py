"""Project Management record actions (owner request, 2026-12-10): hold / cancel / reopen a project, cancel and
reopen a milestone's task, correct a checklist item, correct / remove your own remark (same day, before a
reply), correct a time entry, correct / remove a WBS comment and chat message, and the admin overrides of
the delete locks (project outside Planning, milestone with completed tasks) — reason required, audited."""
from datetime import date, timedelta

from app.modules.main.models.audit_log import AuditLog
from app.modules.projects.models.project import PmProject
from app.modules.projects.models.task import PmProjectTask, PmTaskUpdate
from app.tests.test_cov_projects_lifecycle import API, auth, create, make_user, w  # noqa: F401  (w = fixture)
from app.tests.test_pm_department_workflow import activate, add_milestone, add_task, s  # noqa: F401  (s = fixture)

DUE = str(date.today() + timedelta(days=10))


def _admin(db):
    return make_user(db, "ra.admin@x.com", apps=("projects",), role="admin")


def _overrides(db, action):
    db.expire_all()
    return db.query(AuditLog).filter(AuditLog.action == f"admin_override_{action}").count()


def _milestone(client, w, pid, title="GA drawing"):  # noqa: F811  (fixture)
    r = client.post(f"{API}/projects/{pid}/project-tasks", headers=auth(w["pm"]), json={"title": title, "assignee_id": w["pm"].id, "due_date": DUE})
    assert r.status_code == 200, r.text
    return r.json()


def _task(client, w, ms, title="Frame"):  # noqa: F811  (fixture)
    r = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/subtasks", headers=auth(w["pm"]),
                    json={"title": title, "assignee_id": w["pm"].id, "due_date": DUE})
    assert r.status_code == 200, r.text
    return next(x for x in r.json()["subtasks"] if x["title"] == title)


# ── Project: cancel / reopen ─────────────────────────────────────────────

def test_reopen_cancelled_project_brings_back_its_work(client, db, w):  # noqa: F811  (fixture)
    p = create(client, w)
    ms = _milestone(client, w, p["id"])
    url = f"{API}/projects/{p['id']}/transition"
    assert client.post(url, headers=auth(w["pm"]), json={"action": "reopen", "reason": "x"}).status_code == 409  # not closed / cancelled
    r = client.post(url, headers=auth(w["pm"]), json={"action": "cancel", "reason": "Order withdrawn"})
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    db.expire_all()
    assert db.get(PmProjectTask, ms["id"]).status == "cancelled"
    # Reason required; someone who doesn't manage the project is refused.
    assert client.post(url, headers=auth(w["pm"]), json={"action": "reopen"}).status_code == 422
    assert client.post(url, headers=auth(w["viewer"]), json={"action": "reopen", "reason": "Order back"}).status_code == 403
    r = client.post(url, headers=auth(w["pm"]), json={"action": "reopen", "reason": "Customer placed the order again"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "planning" and not r.json().get("cancel_reason")
    db.expire_all()
    t = db.get(PmProjectTask, ms["id"])
    assert t.status == "todo" and t.cancel_reason is None
    assert db.query(AuditLog).filter(AuditLog.entity_id == p["id"], AuditLog.summary.like("%reopened%")).count() >= 1


def test_project_status_feature_is_declared():
    from app.core.permission_registry import MODULES
    feat = MODULES["projects"]["features"]["overview"]["project_status"]
    assert {"edit", "cancel", "approve"} <= set(feat["actions"])


# ── Project delete: admin override ───────────────────────────────────────

def test_admin_deletes_cancelled_project_with_reason_but_not_when_other_modules_point_at_it(client, db, w):  # noqa: F811  (fixture)
    admin = _admin(db)
    p = create(client, w)
    _milestone(client, w, p["id"])
    client.post(f"{API}/projects/{p['id']}/transition", headers=auth(w["pm"]), json={"action": "cancel", "reason": "Order withdrawn"})
    url = f"{API}/projects/{p['id']}"
    normal = client.delete(url, headers=auth(w["partner"]))
    assert normal.status_code == 409 and "cancel it instead" in normal.json()["detail"]
    # A normal user cannot use the override.
    assert client.request("DELETE", url, headers=auth(w["partner"]), json={"override_reason": "Created by mistake twice"}).status_code == 403
    short = client.request("DELETE", url, headers=auth(admin), json={"override_reason": "oops"})
    assert short.status_code == 422 and "Reason for admin override" in short.json()["detail"]

    # Another module points at it (a machine) -> refused even for an admin.
    from app.modules.erp.models.project import Project as Machine
    machine = Machine(serial_number="PEW-RA-1", pm_project_id=p["id"])
    db.add(machine)
    db.commit()
    linked = client.request("DELETE", url, headers=auth(admin), json={"override_reason": "Created by mistake twice"})
    assert linked.status_code == 409 and "registered machine" in linked.json()["detail"]
    db.delete(machine)
    db.commit()

    ok = client.request("DELETE", url, headers=auth(admin), json={"override_reason": "Created by mistake twice"})
    assert ok.status_code == 200, ok.text
    db.expire_all()
    assert db.get(PmProject, p["id"]) is None
    assert db.query(PmProjectTask).filter(PmProjectTask.project_id == p["id"]).count() == 0
    assert _overrides(db, "delete") >= 1


# ── Milestone tasks: cancel / reopen, checklist text ─────────────────────

def test_task_cancel_reopen_and_checklist_text(client, db, w):  # noqa: F811  (fixture)
    p = create(client, w)
    ms = _milestone(client, w, p["id"])
    t1 = _task(client, w, ms, "Frame")
    _task(client, w, ms, "Bogie")
    cancel = f"{API}/pm-ongoing/subtasks/{t1['id']}/cancel"
    assert client.post(cancel, headers=auth(w["pm"]), json={}).status_code == 422
    assert client.post(cancel, headers=auth(w["member"]), json={"reason": "Not needed"}).status_code == 403
    r = client.post(cancel, headers=auth(w["pm"]), json={"reason": "Customer dropped the frame change"})
    assert r.status_code == 200, r.text
    row = next(x for x in r.json()["subtasks"] if x["id"] == t1["id"])
    assert row["status"] == "cancelled" and row["cancel_reason"] == "Customer dropped the frame change" and row["can_reopen"]
    assert r.json()["tasks_total"] == 1
    # A cancelled task can't be edited or ticked until reopened.
    assert client.patch(f"{API}/pm-ongoing/subtasks/{t1['id']}", headers=auth(w["pm"]), json={"title": "X"}).status_code == 409
    assert client.post(f"{API}/pm-ongoing/subtasks/{t1['id']}/status", headers=auth(w["pm"]), json={"done": True}).status_code == 409
    r = client.post(f"{API}/pm-ongoing/subtasks/{t1['id']}/reopen", headers=auth(w["pm"]), json={})
    assert r.status_code == 200 and next(x for x in r.json()["subtasks"] if x["id"] == t1["id"])["status"] == "todo"

    # Checklist item text can be corrected (not its other fields).
    r = client.post(f"{API}/pm-ongoing/subtasks/{t1['id']}/subtasks", headers=auth(w["pm"]), json={"title": "Chek welds"})
    item = next(x for x in r.json()["subtasks"] if x["parent_id"] == t1["id"])
    assert item["can_edit"]
    url = f"{API}/pm-ongoing/subtasks/{item['id']}"
    assert client.patch(url, headers=auth(w["pm"]), json={"due_date": DUE}).status_code == 422
    r = client.patch(url, headers=auth(w["pm"]), json={"title": "Check welds"})
    assert r.status_code == 200 and next(x for x in r.json()["subtasks"] if x["id"] == item["id"])["title"] == "Check welds"

    # A cancelled task does not hold the milestone back.
    client.post(cancel, headers=auth(w["pm"]), json={"reason": "Dropped again"})
    other = next(x for x in client.get(f"{API}/pm-ongoing/tasks/{ms['id']}", headers=auth(w["pm"])).json()["subtasks"] if x["title"] == "Bogie")
    assert client.post(f"{API}/pm-ongoing/subtasks/{other['id']}/status", headers=auth(w["pm"]), json={"done": True}).status_code == 200
    done = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/status", headers=auth(w["pm"]), json={"action": "done"})
    assert done.status_code == 200, done.text


# ── Milestone delete: admin override ─────────────────────────────────────

def test_milestone_with_completed_tasks_deleted_only_by_admin_with_reason(client, db, w):  # noqa: F811  (fixture)
    admin = _admin(db)
    p = create(client, w)
    ms = _milestone(client, w, p["id"])
    t1 = _task(client, w, ms)
    assert client.post(f"{API}/pm-ongoing/subtasks/{t1['id']}/status", headers=auth(w["pm"]), json={"done": True}).status_code == 200
    url = f"{API}/projects/{p['id']}/project-tasks/{ms['id']}"
    r = client.delete(url, headers=auth(w["pm"]))
    assert r.status_code == 409 and "Cancel the milestone instead" in r.json()["detail"]
    assert client.request("DELETE", url, headers=auth(w["pm"]), json={"override_reason": "Duplicate milestone"}).status_code == 403
    r = client.request("DELETE", url, headers=auth(admin), json={"override_reason": "Duplicate milestone entered twice"})
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(PmProjectTask, ms["id"]) is None and _overrides(db, "delete") == 1


# ── Remarks: own, same day, before a reply; admin override ───────────────

def test_remark_edit_delete_rules(client, db, w):  # noqa: F811  (fixture)
    admin = _admin(db)
    p = create(client, w)
    ms = _milestone(client, w, p["id"])
    r = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/remarks", headers=auth(w["pm"]), json={"comment": "Drawing sent"})
    rem = r.json()["remarks"][0]
    assert rem["can_edit"] and rem["can_delete"]
    url = f"{API}/pm-ongoing/remarks/{rem['id']}"
    r = client.patch(url, headers=auth(w["pm"]), json={"comment": "Drawing rev A sent"})
    assert r.status_code == 200 and r.json()["remarks"][0]["comment"] == "Drawing rev A sent" and r.json()["remarks"][0]["edited_at"]
    # Someone else replies -> the author can no longer change it.
    client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/remarks", headers=auth(admin), json={"comment": "Received"})
    assert client.patch(url, headers=auth(w["pm"]), json={"comment": "Changed"}).status_code == 409
    assert client.request("DELETE", url, headers=auth(w["pm"])).status_code == 409
    # Admin: refused without a reason, allowed with one, audited.
    assert client.patch(url, headers=auth(admin), json={"comment": "Fixed typo"}).status_code == 403
    r = client.patch(url, headers=auth(admin), json={"comment": "Fixed typo", "override_reason": "Wrong drawing number"})
    assert r.status_code == 200 and _overrides(db, "edit") == 1
    r = client.request("DELETE", url, headers=auth(admin), json={"override_reason": "Posted on the wrong task"})
    assert r.status_code == 200 and len(r.json()["remarks"]) == 1
    db.expire_all()
    assert db.get(PmTaskUpdate, rem["id"]) is None


# ── WBS task: time entry, comments, chat ─────────────────────────────────

def test_time_entry_comment_and_chat_corrections(client, db, s):  # noqa: F811  (fixture)
    m = add_milestone(client, s)
    activate(client, s)
    task = add_task(client, s, m)
    h = auth(s["member"])
    assert client.post(f"{API}/pm-work/tasks/{task['id']}/start", headers=h).status_code == 200
    d = client.post(f"{API}/pm-work/tasks/{task['id']}/time", headers=h, json={"work_date": str(date.today()), "hours": 2}).json()
    log_id = d["time_logs"][0]["id"]
    url = f"{API}/pm-work/time/{log_id}"
    assert client.patch(url, headers=auth(s["head"]), json={"hours": 3}).status_code == 403
    assert client.patch(url, headers=h, json={"hours": 30}).status_code == 422
    r = client.patch(url, headers=h, json={"hours": 3.5, "note": "GA views"})
    assert r.status_code == 200 and r.json()["time_logs"][0]["hours"] == 3.5 and r.json()["time_logs"][0]["note"] == "GA views"

    d = client.post(f"{API}/pm-work/tasks/{task['id']}/comments", headers=h, json={"comment": "Uplaoded"}).json()
    c = next(u for u in d["updates"] if u["kind"] == "comment")
    r = client.patch(f"{API}/pm-work/comments/{c['id']}", headers=h, json={"comment": "Uploaded"})
    assert r.status_code == 200 and next(u for u in r.json()["updates"] if u["id"] == c["id"])["edited_at"]
    assert client.patch(f"{API}/pm-work/comments/{c['id']}", headers=auth(s["head"]), json={"comment": "x"}).status_code == 403
    assert client.request("DELETE", f"{API}/pm-work/comments/{c['id']}", headers=h).status_code == 200

    msg = client.post(f"{API}/pm-work/milestones/{m['id']}/messages", headers=h, data={"body": "Need the BOM"}).json()
    r = client.patch(f"{API}/pm-work/messages/{msg['id']}", headers=h, json={"body": "Need the BOM rev B"})
    assert r.status_code == 200 and r.json()["body"] == "Need the BOM rev B" and r.json()["edited_at"]
    client.post(f"{API}/pm-work/milestones/{m['id']}/messages", headers=auth(s["head"]), data={"body": "Sending"})
    assert client.request("DELETE", f"{API}/pm-work/messages/{msg['id']}", headers=h).status_code == 409
