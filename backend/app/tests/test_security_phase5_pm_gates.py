"""Security review 2026-11-25, Phase 5: every Project Management route in
projects/routes/work.py (/pm-work) and projects/routes/project_tasks.py
(/pm-ongoing) checks permission AND data scope / record role.

Gaps closed here:
  * GET /pm-ongoing/people and GET /pm-ongoing/departments/{id}/people were open to
    any logged-in user (a full staff directory). They now need the caller to work with
    milestones / tasks, and list only the people the caller's role lets them pick.
  * DELETE /pm-work/files/{id} on a project-level document (not a task / WBS / chat file)
    ignored Documents > Delete; it now applies the same rule as the Documents tab.
The rest of the routes are asserted below as regression checks (tab grant, scope, record role).
"""
# ruff: noqa: F811  (the `s` fixture is imported from test_pm_department_workflow, as in the other PM tests)
from datetime import date, timedelta

from app.modules.main.models.role import Role
from app.modules.projects.models.document import PmProjectDocument
from app.tests.test_pm_department_workflow import (  # noqa: F401  (s is a fixture)
    API, TODAY, activate, add_milestone, add_task, auth, make_user, s,
)

MS_KEY = "projects:overview.milestones"
TASK_KEY = "projects:overview.tasks"
DUE = str(date.today() + timedelta(days=10))


def _ongoing_milestone(client, s, assignee):
    r = client.post(f"{API}/projects/{s['project']['id']}/project-tasks", headers=auth(s["pm"]),
                    json={"title": "GA drawing", "assignee_id": assignee.id, "due_date": DUE})
    assert r.status_code == 200, r.text
    return r.json()


def _limit(db, user, rules):
    role = Role(name=f"Narrow {user.id} {len(rules)} {sorted(rules)[0]}", permissions=["projects:overview:view"], assignee_rules=rules)
    db.add(role)
    user.roles = [role]
    db.commit()


# ── GAP: people pickers ───────────────────────────────────────────────

def test_people_lists_refuse_a_user_with_no_milestone_or_task(client, db, s):
    h = auth(s["other"])  # Stores user, nothing assigned
    r = client.get(f"{API}/pm-ongoing/people", headers=h)
    assert r.status_code == 403, r.text
    assert "no milestone or task" in r.json()["detail"] and "Role & Permissions" in r.json()["detail"]
    r = client.get(f"{API}/pm-ongoing/departments/{s['dept'].id}/people", headers=h)
    assert r.status_code == 403, r.text
    # Not signed in at all.
    assert client.get(f"{API}/pm-ongoing/people").status_code in (401, 403)


def test_people_lists_open_to_people_who_work_with_milestones(client, db, s):
    # Project manager (opens the project workspace).
    assert client.get(f"{API}/pm-ongoing/people", headers=auth(s["pm"])).status_code == 200
    # Management.
    assert client.get(f"{API}/pm-ongoing/people", headers=auth(s["partner"])).status_code == 200
    # Department head.
    r = client.get(f"{API}/pm-ongoing/departments/{s['dept'].id}/people", headers=auth(s["head"]))
    assert r.status_code == 200 and any(p["id"] == s["head"].id and p["is_head"] for p in r.json())
    # A member with no Project Management role, once a milestone is given to them.
    assert client.get(f"{API}/pm-ongoing/people", headers=auth(s["member"])).status_code == 403
    _ongoing_milestone(client, s, s["member"])
    r = client.get(f"{API}/pm-ongoing/people", headers=auth(s["member"]))
    assert r.status_code == 200 and {p["id"] for p in r.json()} >= {s["member"].id, s["pm"].id}


def test_people_list_follows_the_role_assign_rule(client, db, s):
    _limit(db, s["pm"], {MS_KEY: {"mode": "self"}, TASK_KEY: {"mode": "self"}})
    r = client.get(f"{API}/pm-ongoing/people", headers=auth(s["pm"]))
    assert r.status_code == 200 and [p["id"] for p in r.json()] == [s["pm"].id]
    r = client.get(f"{API}/pm-ongoing/departments/{s['dept'].id}/people", headers=auth(s["pm"]))
    assert r.status_code == 200 and all(p["id"] == s["pm"].id for p in r.json())
    # One role wide open -> nobody is hidden.
    _limit(db, s["pm"], {MS_KEY: {"mode": "self"}})
    r = client.get(f"{API}/pm-ongoing/people", headers=auth(s["pm"]))
    assert len(r.json()) > 1


# ── GAP: project-level file delete through /pm-work ───────────────────

def _project_doc(db, s, uploader):
    doc = PmProjectDocument(project_id=s["project"]["id"], doc_type="other", title="PO copy", file_name="po.pdf",
                            file_path="p/po.pdf", sharepoint_path="p/po.pdf", uploaded_by_id=uploader.id)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def test_pm_work_file_delete_of_project_document_needs_documents_delete(client, db, s):
    base = ["projects:my_tasks:view", "projects:my_tasks:edit", "projects:documents:view"]
    uploader = make_user(db, "p5.uploader@x.com", granular_permissions=base)
    doc = _project_doc(db, s, uploader)
    r = client.delete(f"{API}/pm-work/files/{doc.id}", headers=auth(uploader))
    assert r.status_code == 403, r.text
    assert "Delete" in r.json()["detail"] and "Documents" in r.json()["detail"]
    db.refresh(doc)
    assert not doc.is_deleted

    allowed = make_user(db, "p5.uploader2@x.com", granular_permissions=[*base, "projects:documents:delete"])
    doc2 = _project_doc(db, s, allowed)
    # Documents > Delete + uploader: still works, and someone else's file stays refused.
    other = make_user(db, "p5.deleter@x.com", granular_permissions=[*base, "projects:documents:delete"])
    r = client.delete(f"{API}/pm-work/files/{doc2.id}", headers=auth(other))
    assert r.status_code == 403, r.text
    assert client.delete(f"{API}/pm-work/files/{doc2.id}", headers=auth(allowed)).status_code == 200
    db.refresh(doc2)
    assert doc2.is_deleted


def test_pm_work_task_file_delete_still_follows_my_tasks_for_uploader(client, db, s):
    m = add_milestone(client, s)
    activate(client, s)
    task = add_task(client, s, m)
    doc = PmProjectDocument(project_id=s["project"]["id"], task_id=task["id"], doc_type="other", title="x", file_name="x.pdf",
                            file_path="p/x.pdf", sharepoint_path="p/x.pdf", uploaded_by_id=s["member"].id)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    # The task's own file is a My Tasks matter, not a Documents-tab one.
    assert client.delete(f"{API}/pm-work/files/{doc.id}", headers=auth(s["member"])).status_code == 200


# ── Regression: /pm-work gates (tab grant + scope + record role) ───────

def test_pm_work_denies_user_without_the_tab_grant(client, db, s):
    m = add_milestone(client, s)
    activate(client, s)
    task = add_task(client, s, m)
    h = auth(make_user(db, "p5.nogrant@x.com"))  # no role, no grant: deny by default
    for method, path in (
        ("get", "/pm-work/me"), ("get", "/pm-work/my-tasks"), ("get", "/pm-work/department/projects"),
        ("get", f"/pm-work/milestones/{m['id']}"), ("get", f"/pm-work/tasks/{task['id']}"),
        ("get", f"/pm-work/milestones/{m['id']}/messages"),
    ):
        r = getattr(client, method)(f"{API}{path}", headers=h)
        assert r.status_code == 403 and "permission" in r.json()["detail"], (path, r.text)
    for path, body in ((f"/pm-work/tasks/{task['id']}/start", None), (f"/pm-work/tasks/{task['id']}/complete", {"note": "x"}),
                       (f"/pm-work/milestones/{m['id']}/tasks", {"title": "x", "assignee_id": s["member"].id, "due_date": DUE})):
        r = client.post(f"{API}{path}", headers=h, json=body)
        assert r.status_code == 403, (path, r.text)
    assert client.delete(f"{API}/pm-work/tasks/{task['id']}", headers=h).status_code == 403


def test_pm_work_denies_a_permitted_user_who_is_not_on_the_record(client, db, s):
    m = add_milestone(client, s)
    activate(client, s)
    task = add_task(client, s, m)
    # Holds the tabs, but is not on the WBS team / the task's assignee / a head.
    stranger = make_user(db, "p5.stranger@x.com", granular_permissions=[
        "projects:my_tasks:view", "projects:my_tasks:edit", "projects:department_work:view", "projects:department_work:edit"])
    h = auth(stranger)
    assert client.get(f"{API}/pm-work/tasks/{task['id']}", headers=h).status_code == 403
    assert client.get(f"{API}/pm-work/milestones/{m['id']}", headers=h).status_code == 403
    assert client.get(f"{API}/pm-work/milestones/{m['id']}/messages", headers=h).status_code == 403
    assert client.post(f"{API}/pm-work/tasks/{task['id']}/start", headers=h).status_code == 403
    assert client.post(f"{API}/pm-work/tasks/{task['id']}/time", headers=h, json={"work_date": str(TODAY), "hours": 1}).status_code == 403
    assert client.post(f"{API}/pm-work/milestones/{m['id']}/tasks", headers=h, json={
        "title": "x", "assignee_id": s["member"].id, "due_date": str(TODAY + timedelta(days=5))}).status_code == 403
    # The assignee and the lead keep working.
    assert client.get(f"{API}/pm-work/tasks/{task['id']}", headers=auth(s["member"])).status_code == 200
    assert client.post(f"{API}/pm-work/tasks/{task['id']}/start", headers=auth(s["member"])).status_code == 200
    assert client.get(f"{API}/pm-work/milestones/{m['id']}", headers=auth(s["head"])).status_code == 200


def test_pm_work_denies_a_record_outside_the_users_data_scope(client, db, s):
    m = add_milestone(client, s)
    activate(client, s)
    task = add_task(client, s, m)
    scoped = make_user(db, "p5.scoped@x.com", granular_permissions=["projects:my_tasks:view", "projects:my_tasks:edit"])
    scoped.data_access_scopes = {"projects": "own"}
    db.commit()
    r = client.get(f"{API}/pm-work/tasks/{task['id']}", headers=auth(scoped))
    assert r.status_code in (403, 404), r.text


# ── Regression: /pm-ongoing record roles ───────────────────────────────

def test_pm_ongoing_denies_people_who_are_not_on_the_milestone(client, db, s):
    ms = _ongoing_milestone(client, s, s["member"])
    sub = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/subtasks", headers=auth(s["member"]),
                      json={"title": "Frame", "assignee_id": s["member"].id, "due_date": DUE})
    assert sub.status_code == 200, sub.text
    sid = sub.json()["subtasks"][0]["id"]
    h = auth(s["other"])
    assert client.get(f"{API}/pm-ongoing/tasks/{ms['id']}", headers=h).status_code == 403
    assert client.get(f"{API}/pm-ongoing/tasks/{ms['id']}/activity", headers=h).status_code == 403
    assert client.get(f"{API}/pm-ongoing/subtasks/{sid}/activity", headers=h).status_code == 403
    assert client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/status", headers=h, json={"action": "start"}).status_code == 403
    assert client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/subtasks", headers=h, json={"title": "x", "assignee_id": s["other"].id, "due_date": DUE}).status_code == 403
    assert client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/remarks", headers=h, json={"comment": "hi"}).status_code == 403
    assert client.post(f"{API}/pm-ongoing/subtasks/{sid}/status", headers=h, json={"done": True}).status_code == 403
    assert client.patch(f"{API}/pm-ongoing/subtasks/{sid}", headers=h, json={"title": "Renamed"}).status_code == 403
    assert client.delete(f"{API}/pm-ongoing/subtasks/{sid}", headers=h).status_code == 403
    assert client.post(f"{API}/pm-ongoing/subtasks/{sid}/subtasks", headers=h, json={"title": "item"}).status_code == 403
    # The owner still works it; my/ lists only own work.
    assert client.get(f"{API}/pm-ongoing/tasks/{ms['id']}", headers=auth(s["member"])).status_code == 200
    r = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/remarks", headers=auth(s["member"]), json={"comment": "On it"})
    assert r.status_code == 200, r.text
    assert client.get(f"{API}/pm-ongoing/my", headers=h).json() == []
    assert [t["id"] for t in client.get(f"{API}/pm-ongoing/my", headers=auth(s["member"])).json()] == [ms["id"]]


def test_pm_ongoing_workspace_role_owner_can_still_split_their_milestone(client, db, s):
    # A role that opens the project workspace (Overview) inherits the Tasks feature grants from the tab
    # until customised, so the owner of a milestone keeps working it from My Tasks.
    owner = make_user(db, "p5.owner@x.com", granular_permissions=["projects:overview:view"])
    ms = _ongoing_milestone(client, s, owner)
    r = client.post(f"{API}/pm-ongoing/tasks/{ms['id']}/subtasks", headers=auth(owner),
                    json={"title": "Frame", "assignee_id": owner.id, "due_date": DUE})
    assert r.status_code == 200, r.text
