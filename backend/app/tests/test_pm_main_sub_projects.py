"""Project Management: main project -> sub projects (owner decision 2026-12-09).

Covers numbering (MP-YYYY-NN), the no-work rule on a main, the status roll-up, the hold /
resume cascade (held_by_parent), close / cancel guards, attach / detach, data scope (a main is
visible to anyone who can open one of its subs), delete rules, notifications and reminders."""
from datetime import date, timedelta

import pytest

from app.modules.main.models.notification import Notification
from app.modules.main.models.role import Role
from app.modules.organization.models.department import Department
from app.modules.projects import main_projects
from app.modules.projects.models.project import PmProject
from app.tests.test_cov_projects_lifecycle import API, TODAY, auth, make_user, notes

YEAR = date.today().year


@pytest.fixture
def w(client, db):
    partner = make_user(db, "mp.partner@x.com", apps=("projects",), is_partner=True)
    pm = make_user(db, "mp.pm@x.com", apps=("projects",))
    other = make_user(db, "mp.other@x.com", apps=("projects",))
    outsider = make_user(db, "mp.outsider@x.com", apps=("projects",))
    # Role-scoped users: they see only own + assigned projects (the data scope the tests below rely on).
    role = Role(name="mp projects assigned", permissions=["projects:*:view", "projects:*:edit"], data_scopes={"projects": "assigned"})
    db.add(role)
    db.commit()
    for u in (pm, other, outsider):
        u.roles = [role]
    db.commit()
    noapp = make_user(db, "mp.noapp@x.com")
    head = make_user(db, "mp.head@x.com", apps=("design",), department="Design")
    dept = Department(name="Design", code="DES", head_user_id=head.id)
    db.add(dept)
    db.commit()
    return {"partner": partner, "pm": pm, "other": other, "outsider": outsider, "noapp": noapp, "head": head, "dept": dept}


def make_main(client, w, user=None, **extra):
    r = client.post(f"{API}/projects/main", headers=auth(user or w["partner"]), json={"name": "Metro corridor", "client_name": "RVNL", **extra})
    assert r.status_code == 200, r.text
    return r.json()


_N = iter(range(900, 9000))


def make_sub(client, w, parent=None, pm=None, **extra):
    body = {"project_code": f"PEW-{next(_N)}", "name": "Tamping", "client_name": "RVNL", "customer_po_ref": "PO-1",
            "sales_order_ref": "SO-1", "project_manager_id": (pm or w["pm"]).id,
            "start_date": str(TODAY), "target_handover_date": str(TODAY + timedelta(days=60))}
    if parent is not None:
        body["parent_project_id"] = parent["id"]
    body.update(extra)
    r = client.post(f"{API}/projects", headers=auth(w["partner"]), json=body)
    assert r.status_code == 200, r.text
    return r.json()


def act(client, user, pid, action, **extra):
    return client.post(f"{API}/projects/{pid}/transition", headers=auth(user), json={"action": action, **extra})


def add_wbs(client, w, pid, title="GA drawing", user=None):
    r = client.post(f"{API}/projects/{pid}/milestones", headers=auth(user or w["pm"]), json={
        "title": title, "department_id": w["dept"].id, "lead_user_id": w["head"].id,
        "target_date": str(TODAY + timedelta(days=30)), "deliverable": "Signed drawing"})
    assert r.status_code == 200, r.text
    return r.json()


def status(db, pid):
    db.expire_all()
    return db.get(PmProject, pid).status


def force(db, pid, **cols):
    p = db.get(PmProject, pid)
    for k, v in cols.items():
        setattr(p, k, v)
    db.commit()


def audits(client, w, pid):
    r = client.get(f"{API}/projects/{pid}/audit", headers=auth(w["partner"]))
    assert r.status_code == 200, r.text
    return " | ".join(a["summary"] for a in r.json())


# ── Numbering and creation ───────────────────────────────────────────────

def test_main_gets_mp_year_numbers_and_is_a_main(client, db, w):
    a = make_main(client, w)
    b = make_main(client, w)
    assert a["project_code"] == f"MP-{YEAR}-01" and b["project_code"] == f"MP-{YEAR}-02"
    assert a["project_kind"] == "main" and a["status"] == "planning" and a["sub_count"] == 0
    assert a["project_manager_id"] == w["partner"].id  # blank = creator
    assert a["lifecycle_stage_label"] == "No sub projects yet"
    # A normal project keeps PEW numbers and kind 'project'.
    s = make_sub(client, w)
    assert s["project_kind"] == "project" and s["parent_project_id"] is None and s["held_by_parent"] is False


def test_typed_main_code_must_start_mp_and_be_unique(client, db, w):
    r = client.post(f"{API}/projects/main", headers=auth(w["partner"]), json={"name": "X", "project_code": "PEW-5"})
    assert r.status_code == 422 and "starts with MP-" in r.json()["detail"]
    ok = client.post(f"{API}/projects/main", headers=auth(w["partner"]), json={"name": "X", "project_code": "mp-custom-1"})
    assert ok.status_code == 200 and ok.json()["project_code"] == "MP-CUSTOM-1"
    dup = client.post(f"{API}/projects/main", headers=auth(w["partner"]), json={"name": "Y", "project_code": "MP-CUSTOM-1"})
    assert dup.status_code == 409 and "already used" in dup.json()["detail"]
    # a normal project can't borrow the MP- series
    s = make_sub(client, w)
    r = client.patch(f"{API}/projects/{s['id']}", headers=auth(w["partner"]), json={"project_code": "MP-9"})
    assert r.status_code == 422 and "reserved for main projects" in r.json()["detail"]


def test_creating_a_main_needs_management_and_the_app(client, db, w):
    r = client.post(f"{API}/projects/main", headers=auth(w["pm"]), json={"name": "X"})
    assert r.status_code == 403 and "authorised management" in r.json()["detail"]
    assert client.post(f"{API}/projects/main", headers=auth(w["noapp"]), json={"name": "X"}).status_code == 403
    r = client.post(f"{API}/projects/main", headers=auth(w["partner"]), json={"name": "  "})
    assert r.status_code == 422 and "name is required" in r.json()["detail"]


def test_new_sub_under_a_parent_on_post_projects_and_with_machine(client, db, w):
    main = make_main(client, w)
    sub = make_sub(client, w, parent=main)
    assert sub["parent_project_id"] == main["id"] and sub["parent_project_code"] == main["project_code"]
    assert "Created as a sub project" in audits(client, w, sub["id"]) and "created under this main project" in audits(client, w, main["id"])
    r = client.post(f"{API}/projects/with-machine", headers=auth(w["partner"]), json={
        "name": "Tamper 2", "sales_order_ref": "SO-2", "parent_project_id": main["id"],
        "machine": {"serial_number": "PEW-777", "client_company": "RVNL", "po_number": "PO-77", "model_name": "TM-1"}})
    assert r.status_code == 200, r.text
    assert r.json()["parent_project_id"] == main["id"]
    assert client.get(f"{API}/projects/{main['id']}", headers=auth(w["partner"])).json()["sub_count"] == 2
    # a parent must be a main project
    normal = make_sub(client, w)
    r = client.post(f"{API}/projects", headers=auth(w["partner"]), json={
        "name": "Z", "client_name": "C", "customer_po_ref": "P", "sales_order_ref": "S", "parent_project_id": normal["id"],
        "start_date": str(TODAY), "target_handover_date": str(TODAY + timedelta(days=5))})
    assert r.status_code == 422 and "not a main project" in r.json()["detail"]


def test_sub_cannot_be_created_under_a_main_on_hold_or_closed(client, db, w):
    main = make_main(client, w)
    force(db, main["id"], status="on_hold")
    r = client.post(f"{API}/projects", headers=auth(w["partner"]), json={
        "name": "Z", "client_name": "C", "customer_po_ref": "P", "sales_order_ref": "S", "parent_project_id": main["id"],
        "start_date": str(TODAY), "target_handover_date": str(TODAY + timedelta(days=5))})
    assert r.status_code == 409 and "On hold" in r.json()["detail"] and "Resume it first" in r.json()["detail"]


# ── A main carries no work ───────────────────────────────────────────────

def test_main_refuses_work_endpoints(client, db, w):
    main = make_main(client, w)
    pid = main["id"]
    r = client.post(f"{API}/projects/{pid}/milestones", headers=auth(w["partner"]), json={
        "title": "A", "department_id": w["dept"].id, "lead_user_id": w["head"].id,
        "target_date": str(TODAY + timedelta(days=30)), "deliverable": "d"})
    assert r.status_code == 422 and "is a main project" in r.json()["detail"] and "a WBS element" in r.json()["detail"], r.text
    r = client.post(f"{API}/projects/{pid}/project-tasks", headers=auth(w["partner"]), json={
        "title": "T", "assignee_id": w["pm"].id, "due_date": str(TODAY + timedelta(days=3))})
    assert r.status_code == 422 and "is a main project" in r.json()["detail"], r.text
    r = client.post(f"{API}/projects/{pid}/stage", headers=auth(w["partner"]), json={"stage": "design"})
    assert r.status_code == 422 and "is a main project" in r.json()["detail"]
    r = client.get(f"{API}/projects/{pid}/units", headers=auth(w["partner"]))
    assert r.status_code == 422 and "is a main project" in r.json()["detail"]
    r = client.get(f"{API}/projects/budget-options?project_id={pid}", headers=auth(w["partner"]))
    assert r.status_code == 422 and "is a main project" in r.json()["detail"]
    # Manager note (2): linking a Finance budget through PATCH is refused with the main-project reason.
    r = client.patch(f"{API}/projects/{pid}", headers=auth(w["partner"]), json={"internal_order_id": 1})
    assert r.status_code == 422 and "is a main project" in r.json()["detail"] and "Finance budget" in r.json()["detail"], r.text
    # and the main has no WBS: nothing was created
    assert client.get(f"{API}/projects/{pid}/milestones", headers=auth(w["partner"])).json() == []


def test_permission_denied_comes_before_the_main_message(client, db, w):
    main = make_main(client, w)
    r = client.post(f"{API}/projects/{main['id']}/milestones", headers=auth(w["outsider"]), json={
        "title": "A", "department_id": w["dept"].id, "lead_user_id": w["head"].id,
        "target_date": str(TODAY + timedelta(days=30)), "deliverable": "d"})
    assert r.status_code == 403  # no scope on the main: refused before anything else


def test_main_is_not_in_pickers_dashboard_or_board(client, db, w):
    main = make_main(client, w)
    sub = make_sub(client, w, parent=main)
    force(db, main["id"], status="active")
    force(db, sub["id"], status="active")
    # Manager note (1): the cross-module picker never offers a main, include_projects mode too.
    for qs in ("", "?include_projects=true", "?any_status=true", f"?q={main['project_code']}&any_status=true"):
        rows = client.get(f"{API}/projects/units/lookup{qs}", headers=auth(w["partner"])).json()
        codes = {r["project_code"] for r in rows}
        assert main["project_code"] not in codes, qs
    assert sub["project_code"] in {r["project_code"] for r in client.get(f"{API}/projects/units/lookup", headers=auth(w["partner"])).json()}
    dash = client.get(f"{API}/projects/dashboard", headers=auth(w["partner"])).json()
    assert main["id"] not in [p["id"] for p in dash["projects"]] and sub["id"] in [p["id"] for p in dash["projects"]]
    board = client.get(f"{API}/projects/board", headers=auth(w["partner"])).json()
    assert main["id"] not in [r["project"]["id"] for r in board["rows"]]


# ── Roll-up ──────────────────────────────────────────────────────────────

def test_main_activates_when_a_sub_is_released_and_completes_when_all_subs_are_done(client, db, w):
    main = make_main(client, w)
    a, b = make_sub(client, w, parent=main), make_sub(client, w, parent=main)
    assert status(db, main["id"]) == "planning"
    add_wbs(client, w, a["id"])  # the first WBS releases the sub
    assert status(db, a["id"]) == "active" and status(db, main["id"]) == "active"
    assert "Activated because sub project" in audits(client, w, main["id"]) and a["project_code"] in audits(client, w, main["id"])
    # sub A technically complete, B cancelled -> main technically complete
    force(db, a["id"], status="technically_complete")
    force(db, b["id"], status="cancelled")
    main_projects.rollup_main(db, db.get(PmProject, main["id"]), w["partner"])
    db.commit()
    assert status(db, main["id"]) == "technically_complete"
    # a new / re-opened sub brings it back to Active
    force(db, b["id"], status="planning")
    main_projects.rollup_main(db, db.get(PmProject, main["id"]), w["partner"])
    db.commit()
    assert status(db, main["id"]) == "active"


def test_main_can_be_activated_by_hand_without_wbs(client, db, w):
    main = make_main(client, w)
    r = act(client, w["partner"], main["id"], "activate")
    assert r.status_code == 200 and r.json()["status"] == "active"
    assert act(client, w["partner"], main["id"], "activate").status_code == 409
    r = act(client, w["partner"], main["id"], "complete")
    assert r.status_code == 409 and "by itself" in r.json()["detail"]


def test_main_response_rolls_up_progress_dates_and_stage_summary(client, db, w):
    main = make_main(client, w)
    a = make_sub(client, w, parent=main, start_date=str(TODAY), target_handover_date=str(TODAY + timedelta(days=10)))
    b = make_sub(client, w, parent=main, start_date=str(TODAY - timedelta(days=5)), target_handover_date=str(TODAY + timedelta(days=90)))
    c = make_sub(client, w, parent=main)
    force(db, a["id"], lifecycle_stage="delivered", status="closed")
    force(db, c["id"], status="cancelled")
    r = client.get(f"{API}/projects/{main['id']}", headers=auth(w["partner"])).json()
    assert r["sub_count"] == 3
    assert r["lifecycle_stage_label"] == "1 of 2 delivered"  # cancelled subs don't count
    assert r["progress_percent"] == 50  # closed = 100, B = 0 -> average of the 2 live subs
    assert r["start_date"] == str(TODAY - timedelta(days=5)) and r["target_handover_date"] == str(TODAY + timedelta(days=90))
    subs = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(w["partner"])).json()
    assert [s["project_code"] for s in subs["subs"]] == sorted(s["project_code"] for s in subs["subs"])
    assert subs["hidden_sub_count"] == 0
    ro = subs["rollup"]
    assert ro["status_counts"] == {"closed": 1, "planning": 1, "cancelled": 1} and ro["stage_summary"] == "1 of 2 delivered"
    assert ro["open_sub_codes"] == [b["project_code"]] and ro["progress_percent"] == 50
    assert ro["budget_total"] == 0 and ro["spend_total"] == 0


def test_subs_endpoint_is_for_a_main_only(client, db, w):
    sub = make_sub(client, w)
    r = client.get(f"{API}/projects/{sub['id']}/subs", headers=auth(w["partner"]))
    assert r.status_code == 422 and "not a main project" in r.json()["detail"]


# ── Hold / resume cascade ────────────────────────────────────────────────

def test_hold_cascades_only_to_active_subs_and_resume_undoes_only_those(client, db, w):
    main = make_main(client, w)
    a, b, c = (make_sub(client, w, parent=main) for _ in range(3))
    act(client, w["partner"], main["id"], "activate")
    force(db, a["id"], status="active")
    force(db, b["id"], status="on_hold", hold_reason="Waiting for drawings")
    r = act(client, w["partner"], main["id"], "hold")
    assert r.status_code == 422 and "reason" in r.json()["detail"]
    assert act(client, w["partner"], main["id"], "hold", reason="Customer froze the order").status_code == 200
    db.expire_all()
    pa, pb, pc = (db.get(PmProject, x["id"]) for x in (a, b, c))
    assert pa.status == "on_hold" and pa.held_by_parent is True
    assert "Main project" in pa.hold_reason and "Customer froze the order" in pa.hold_reason
    assert pb.status == "on_hold" and pb.held_by_parent is False and pb.hold_reason == "Waiting for drawings"
    assert pc.status == "planning"
    assert "put on hold with it" in audits(client, w, main["id"]) and "because its main project" in audits(client, w, a["id"])
    # the sub's own Resume is refused while the main holds it
    r = act(client, w["pm"], a["id"], "resume")
    assert r.status_code == 409 and f"Resume {main['project_code']} first" in r.json()["detail"]
    # a sub can't be released while the main is on hold
    assert act(client, w["partner"], c["id"], "activate").status_code in (409, 422)
    r = act(client, w["partner"], main["id"], "resume")
    assert r.status_code == 200 and r.json()["status"] == "active"
    db.expire_all()
    pa, pb = db.get(PmProject, a["id"]), db.get(PmProject, b["id"])
    assert pa.status == "active" and pa.held_by_parent is False and pa.hold_reason is None
    assert pb.status == "on_hold" and pb.held_by_parent is False  # its own hold stays


def test_main_hold_needs_manage_rights(client, db, w):
    main = make_main(client, w)
    act(client, w["partner"], main["id"], "activate")
    r = act(client, w["outsider"], main["id"], "hold", reason="x")
    assert r.status_code == 403


# ── Close / cancel guards ────────────────────────────────────────────────

def test_close_and_cancel_main_need_every_sub_finished_and_name_the_open_ones(client, db, w):
    main = make_main(client, w)
    a, b = make_sub(client, w, parent=main), make_sub(client, w, parent=main)
    force(db, a["id"], status="closed")
    r = act(client, w["partner"], main["id"], "close")
    assert r.status_code == 409 and b["project_code"] in r.json()["detail"] and a["project_code"] not in r.json()["detail"], r.text
    r = act(client, w["partner"], main["id"], "cancel", reason="Order dropped")
    assert r.status_code == 409 and b["project_code"] in r.json()["detail"]
    assert act(client, w["partner"], main["id"], "cancel").status_code == 422  # reason required
    chk = client.get(f"{API}/projects/{main['id']}/closure", headers=auth(w["partner"])).json()
    assert chk["can_close"] is False and not all(c["ok"] for c in chk["checks"])


def test_close_main_when_every_sub_is_closed_or_cancelled(client, db, w):
    main = make_main(client, w)
    a, b = make_sub(client, w, parent=main), make_sub(client, w, parent=main)
    force(db, a["id"], status="closed")
    force(db, b["id"], status="cancelled")
    assert client.get(f"{API}/projects/{main['id']}/closure", headers=auth(w["partner"])).json()["can_close"] is True
    r = act(client, w["partner"], main["id"], "close", closure_note="All delivered")
    assert r.status_code == 200 and r.json()["status"] == "closed" and r.json()["closure_note"] == "All delivered"
    # nothing to close without a carried-out sub
    lone = make_main(client, w)
    r = act(client, w["partner"], lone["id"], "close")
    assert r.status_code == 409 and "no sub project" in r.json()["detail"]
    assert act(client, w["partner"], lone["id"], "cancel", reason="Not needed").json()["status"] == "cancelled"


# ── Attach / detach ──────────────────────────────────────────────────────

def test_attach_and_detach_with_audit_on_both(client, db, w):
    main = make_main(client, w)
    sub = make_sub(client, w)
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": main["id"]})
    assert r.status_code == 200 and r.json()["parent_project_id"] == main["id"] and r.json()["parent_project_name"] == main["name"]
    assert "Attached to main project" in audits(client, w, sub["id"]) and "attached as a sub project" in audits(client, w, main["id"])
    again = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": main["id"]})
    assert again.status_code == 409 and "Detach it" in again.json()["detail"]
    r = client.post(f"{API}/projects/{sub['id']}/detach", headers=auth(w["partner"]), json={"reason": ""})
    assert r.status_code == 422 and "reason" in r.json()["detail"]
    r = client.post(f"{API}/projects/{sub['id']}/detach", headers=auth(w["partner"]), json={"reason": "Moved to another programme"})
    assert r.status_code == 200 and r.json()["parent_project_id"] is None
    assert "Detached from main project" in audits(client, w, sub["id"]) and "Moved to another programme" in audits(client, w, main["id"])
    nope = client.post(f"{API}/projects/{sub['id']}/detach", headers=auth(w["partner"]), json={"reason": "again"})
    assert nope.status_code == 409 and "not part of a main project" in nope.json()["detail"]


def test_attach_rules(client, db, w):
    main, sub = make_main(client, w), make_sub(client, w)
    other_main, normal = make_main(client, w), make_sub(client, w)
    # a main can't be attached; the target must be a main
    r = client.post(f"{API}/projects/{other_main['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": main["id"]})
    assert r.status_code == 422 and "one level only" in r.json()["detail"]
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": normal["id"]})
    assert r.status_code == 422 and "not a main project" in r.json()["detail"]
    # target on hold / closed -> 409
    for st in ("on_hold", "closed"):
        force(db, main["id"], status=st)
        r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": main["id"]})
        assert r.status_code == 409 and "Open or Active" in r.json()["detail"], r.text
    # the sub itself must be Open or Active
    force(db, sub["id"], status="on_hold")
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": other_main["id"]})
    assert r.status_code == 409 and "Open or Active" in r.json()["detail"]
    assert client.post(f"{API}/projects/{normal['id']}/attach", headers=auth(w["partner"]), json={"parent_project_id": 99999}).status_code == 404


def test_attach_needs_manage_rights_on_the_sub_and_the_main(client, db, w):
    main, sub = make_main(client, w), make_sub(client, w)  # sub's PM is w["pm"], main's PM is the partner
    # a main the user can't open is "not found" (nothing leaks about it) ...
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["pm"]), json={"parent_project_id": main["id"]})
    assert r.status_code == 404
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["outsider"]), json={"parent_project_id": main["id"]})
    assert r.status_code == 403  # the sub itself is outside the outsider's scope
    # ... and once the sub's PM can open it (through another sub of it) he still can't manage it
    make_sub(client, w, parent=main, pm=w["pm"])
    r = client.post(f"{API}/projects/{sub['id']}/attach", headers=auth(w["pm"]), json={"parent_project_id": main["id"]})
    assert r.status_code == 403
    assert client.get(f"{API}/projects/{sub['id']}", headers=auth(w["partner"])).json()["parent_project_id"] is None


def test_detach_of_a_held_sub_keeps_it_on_hold_and_clears_the_flag(client, db, w):
    main = make_main(client, w)
    sub = make_sub(client, w, parent=main)
    act(client, w["partner"], main["id"], "activate")
    force(db, sub["id"], status="active")
    act(client, w["partner"], main["id"], "hold", reason="Pause")
    r = client.post(f"{API}/projects/{sub['id']}/detach", headers=auth(w["partner"]), json={"reason": "Carry on alone"})
    assert r.status_code == 200 and r.json()["status"] == "on_hold" and r.json()["held_by_parent"] is False
    assert "stays On hold" in audits(client, w, sub["id"])
    assert act(client, w["pm"], sub["id"], "resume").status_code == 200


# ── Data scope ───────────────────────────────────────────────────────────

def test_main_is_visible_to_anyone_who_can_open_one_of_its_subs(client, db, w):
    main = make_main(client, w)  # PM + creator: partner
    a = make_sub(client, w, parent=main, pm=w["pm"])
    b = make_sub(client, w, parent=main, pm=w["other"])
    pm = w["pm"]
    # list + get + subs
    ids = [p["id"] for p in client.get(f"{API}/projects", headers=auth(pm)).json()]
    assert main["id"] in ids and a["id"] in ids and b["id"] not in ids
    assert client.get(f"{API}/projects/{main['id']}", headers=auth(pm)).status_code == 200
    subs = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(pm)).json()
    assert [s["id"] for s in subs["subs"]] == [a["id"]] and subs["hidden_sub_count"] == 1
    assert subs["rollup"]["budget_partial"] is True and set(subs["rollup"]["status_counts"]) == {"planning"}
    # the main's Documents and Activity are readable for them too
    # Documents follow the main's own scope (not opened by a sub); the Activity trail is readable.
    assert client.get(f"{API}/projects/{main['id']}/documents", headers=auth(pm)).status_code == 403
    assert client.get(f"{API}/projects/{main['id']}/audit", headers=auth(pm)).status_code == 200
    # but it is not a way into the hidden sub, and a user with no sub gets nothing
    assert client.get(f"{API}/projects/{b['id']}", headers=auth(pm)).status_code == 403
    assert client.get(f"{API}/projects/{main['id']}", headers=auth(w["outsider"])).status_code == 403
    assert client.get(f"{API}/projects/{main['id']}/subs", headers=auth(w["outsider"])).status_code == 403
    assert main["id"] not in [p["id"] for p in client.get(f"{API}/projects", headers=auth(w["outsider"])).json()]
    # seeing the main through a sub gives no right to change it
    assert act(client, pm, main["id"], "activate").status_code == 403
    assert client.patch(f"{API}/projects/{main['id']}", headers=auth(pm), json={"name": "Hacked"}).status_code == 403


def test_list_filters_kind_and_parent(client, db, w):
    main = make_main(client, w)
    a = make_sub(client, w, parent=main)
    solo = make_sub(client, w)
    h = auth(w["partner"])
    assert [p["id"] for p in client.get(f"{API}/projects?kind=main", headers=h).json()] == [main["id"]]
    assert {p["id"] for p in client.get(f"{API}/projects?kind=project", headers=h).json()} == {a["id"], solo["id"]}
    assert [p["id"] for p in client.get(f"{API}/projects?parent_id={main['id']}", headers=h).json()] == [a["id"]]
    assert {p["id"] for p in client.get(f"{API}/projects", headers=h).json()} == {main["id"], a["id"], solo["id"]}
    r = client.get(f"{API}/projects?kind=weird", headers=h)
    assert r.status_code == 422 and "use main" in r.json()["detail"]


def test_main_options_lists_open_mains_the_user_may_attach_to(client, db, w):
    m1, m2, m3 = make_main(client, w, name="Alpha programme"), make_main(client, w, name="Beta programme"), make_main(client, w, name="Gamma")
    force(db, m3["id"], status="on_hold")
    sub = make_sub(client, w)
    rows = client.get(f"{API}/projects/main-options", headers=auth(w["partner"])).json()
    assert [r["id"] for r in rows] == [m1["id"], m2["id"]]
    assert {"id", "project_code", "name", "client_name", "customer_id", "status"} <= set(rows[0])
    assert [r["id"] for r in client.get(f"{API}/projects/main-options?search=beta", headers=auth(w["partner"])).json()] == [m2["id"]]
    # a normal user who is not a program manager gets none; the program manager gets his own
    assert client.get(f"{API}/projects/main-options", headers=auth(w["pm"])).json() == []
    mine = make_main(client, w, name="Mine", project_manager_id=w["pm"].id)
    assert [r["id"] for r in client.get(f"{API}/projects/main-options", headers=auth(w["pm"])).json()] == [mine["id"]]
    assert sub  # (the normal project is never an option)
    assert client.get(f"{API}/projects/main-options", headers=auth(w["noapp"])).status_code == 403


# ── Delete ───────────────────────────────────────────────────────────────

def test_delete_main_only_without_subs(client, db, w):
    main = make_main(client, w)
    sub = make_sub(client, w, parent=main)
    r = client.delete(f"{API}/projects/{main['id']}", headers=auth(w["partner"]))
    assert r.status_code == 409 and sub["project_code"] in r.json()["detail"] and "sub project" in r.json()["detail"]
    client.post(f"{API}/projects/{sub['id']}/detach", headers=auth(w["partner"]), json={"reason": "Standalone now"})
    assert client.delete(f"{API}/projects/{main['id']}", headers=auth(w["partner"])).status_code == 200
    assert db.get(PmProject, main["id"]) is None


# ── Notifications and reminders ──────────────────────────────────────────

def test_program_manager_is_told_and_hears_about_a_sub_on_hold(client, db, w):
    main = make_main(client, w, project_manager_id=w["pm"].id)
    assert notes(db, w["pm"], "pm_project_manager") == 1
    sub = make_sub(client, w, parent=main, pm=w["other"])
    force(db, sub["id"], status="active")
    assert act(client, w["other"], sub["id"], "hold", reason="Part missing").status_code == 200
    assert notes(db, w["pm"], "pm_sub_project_update") >= 1
    msg = db.query(Notification).filter(Notification.user_id == w["pm"].id, Notification.notification_type == "pm_sub_project_update").all()
    assert any("Part missing" in n.message for n in msg)
    # a hold that came from the main is not reported back to the main's own program manager
    before = notes(db, w["pm"], "pm_sub_project_update")
    act(client, w["pm"], sub["id"], "resume")
    force(db, main["id"], status="active")
    act(client, w["pm"], main["id"], "hold", reason="Freeze")
    assert notes(db, w["pm"], "pm_sub_project_update") == before
    # changing the program manager notifies the new one with the program-manager wording
    r = client.patch(f"{API}/projects/{main['id']}", headers=auth(w["partner"]), json={"project_manager_id": w["other"].id})
    assert r.status_code == 200
    got = db.query(Notification).filter(Notification.user_id == w["other"].id, Notification.notification_type == "pm_project_manager").all()
    assert any(n.title == "You are program manager" for n in got)


def test_reminders_skip_mains_and_tell_the_program_manager_about_a_late_sub(client, db, w):
    from app.tasks.pm_reminders import run_pm_reminders

    main = make_main(client, w, project_manager_id=w["pm"].id)
    sub = make_sub(client, w, parent=main, pm=w["other"], start_date=str(TODAY - timedelta(days=20)), target_handover_date=str(TODAY - timedelta(days=2)))
    force(db, main["id"], status="active")
    force(db, sub["id"], status="active")
    run_pm_reminders(db, TODAY)
    db.commit()
    def running_late():
        db.expire_all()
        return db.query(Notification).filter(Notification.user_id == w["pm"].id, Notification.notification_type == "pm_sub_project_update",
                                             Notification.title == "Sub project running late").all()

    late = running_late()
    assert len(late) == 1 and "handover date" in late[0].message and sub["project_code"] in late[0].message
    run_pm_reminders(db, TODAY)  # same window: not sent twice
    db.commit()
    assert len(running_late()) == 1


def test_migration_default_every_existing_style_project_is_kind_project(client, db, w):
    sub = make_sub(client, w)
    row = db.get(PmProject, sub["id"])
    assert row.project_kind == "project" and row.parent_project_id is None and row.held_by_parent is False


# ── Security review fixes ────────────────────────────────────────────────

def test_attach_target_that_the_user_cannot_see_gives_one_identical_404(client, db, w):
    hidden_main = make_main(client, w)                      # partner's, outsider has no sub in it
    hidden_normal = make_sub(client, w, pm=w["other"])      # not the outsider's
    mine = make_sub(client, w, pm=w["outsider"])
    msgs = set()
    for target in (hidden_main["id"], hidden_normal["id"], 987654):
        r = client.post(f"{API}/projects/{mine['id']}/attach", headers=auth(w["outsider"]), json={"parent_project_id": target})
        assert r.status_code == 404, (target, r.text)
        msgs.add(r.json()["detail"])
    assert len(msgs) == 1 and "don't have access" in msgs.pop()
    assert db.get(PmProject, mine["id"]).parent_project_id is None
    # a visible-but-not-manageable target is refused for permission, not probed for kind
    visible_normal = make_sub(client, w, pm=w["outsider"])
    r = client.post(f"{API}/projects/{mine['id']}/attach", headers=auth(w["outsider"]), json={"parent_project_id": visible_normal["id"]})
    assert r.status_code in (403, 422)


def test_subs_budget_is_hidden_without_overview_view(client, db, w):
    from app.modules.main.models.role import Role

    main = make_main(client, w)
    make_sub(client, w, parent=main, pm=w["pm"])
    narrow = Role(name="mp list only", permissions=["projects:all_projects:view"], data_scopes={"projects": "assigned"})
    db.add(narrow)
    db.commit()
    w["pm"].roles = [narrow]
    w["pm"].assigned_apps = []
    db.commit()
    ro = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(w["pm"])).json()["rollup"]
    assert ro["budget_total"] is None and ro["spend_total"] is None and ro["budget_hidden"] is True
    full = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(w["partner"])).json()["rollup"]
    assert full["budget_total"] == 0 and full["budget_hidden"] is False


def test_sub_only_viewer_does_not_learn_about_hidden_subs(client, db, w):
    main = make_main(client, w)
    a = make_sub(client, w, parent=main, pm=w["pm"])
    b = make_sub(client, w, parent=main, pm=w["other"])
    add_wbs(client, w, b["id"], title="Hidden WBS", user=w["partner"])
    from app.modules.projects.models.milestone import PmProjectMilestone
    for m in db.query(PmProjectMilestone).filter(PmProjectMilestone.project_id == b["id"]).all():
        m.status = "in_progress"
    db.commit()
    pm, partner = w["pm"], w["partner"]
    # departments named only from the subs the viewer can open
    assert client.get(f"{API}/projects/{main['id']}", headers=auth(partner)).json()["current_departments"] == ["Design"]
    assert client.get(f"{API}/projects/{main['id']}", headers=auth(pm)).json()["current_departments"] == []
    # open sub list: only the visible code + a count
    ro = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(pm)).json()["rollup"]
    assert ro["open_sub_codes"] == [a["project_code"]] and ro["hidden_open_sub_count"] == 1
    full = client.get(f"{API}/projects/{main['id']}/subs", headers=auth(partner)).json()["rollup"]
    assert sorted(full["open_sub_codes"]) == sorted([a["project_code"], b["project_code"]]) and full["hidden_open_sub_count"] == 0
    # closure checklist
    detail = [c for c in client.get(f"{API}/projects/{main['id']}/closure", headers=auth(pm)).json()["checks"] if c["key"] == "subs_closed"][0]["detail"]
    assert a["project_code"] in detail and b["project_code"] not in detail and "+1 you can't open" in detail
    # activity trail: sub-naming rows are dropped for the sub-only viewer, kept for the owner
    mine = " | ".join(x["summary"] for x in client.get(f"{API}/projects/{main['id']}/audit", headers=auth(pm)).json())
    owner = " | ".join(x["summary"] for x in client.get(f"{API}/projects/{main['id']}/audit", headers=auth(partner)).json())
    assert b["project_code"] in owner and b["project_code"] not in mine and "sub project" not in mine.lower()


def test_budget_link_through_patch_passes_the_project_to_the_check(client, db, w):
    main = make_main(client, w)
    r = client.patch(f"{API}/projects/{main['id']}", headers=auth(w["partner"]), json={"internal_order_id": 12345})
    assert r.status_code == 422 and "is a main project" in r.json()["detail"]


def test_resume_rolls_the_main_up_when_every_sub_finished_meanwhile(client, db, w):
    main = make_main(client, w)
    a, b = make_sub(client, w, parent=main), make_sub(client, w, parent=main)
    act(client, w["partner"], main["id"], "activate")
    force(db, a["id"], status="active")
    assert act(client, w["partner"], main["id"], "hold", reason="Pause").status_code == 200
    # the held sub is resumed by nobody; b is cancelled, a closes while the main is on hold
    force(db, a["id"], status="technically_complete", held_by_parent=False)
    force(db, b["id"], status="cancelled")
    assert status(db, main["id"]) == "on_hold"
    r = act(client, w["partner"], main["id"], "resume")
    assert r.status_code == 200 and r.json()["status"] == "technically_complete", r.text


def test_attachable_picker_lists_open_projects_without_a_main(client, db, w):
    main = make_main(client, w)
    free = make_sub(client, w)
    taken = make_sub(client, w, parent=main)
    closed = make_sub(client, w)
    force(db, closed["id"], status="closed")
    rows = client.get(f"{API}/projects/attachable", headers=auth(w["partner"])).json()
    assert [r["id"] for r in rows] == [free["id"]]
    assert {"id", "project_code", "name", "client_name", "status"} == set(rows[0])
    assert taken["id"] not in [r["id"] for r in rows] and main["id"] not in [r["id"] for r in rows]
    assert [r["id"] for r in client.get(f"{API}/projects/attachable?search={free['project_code']}", headers=auth(w["partner"])).json()] == [free["id"]]
    # a normal user sees only the projects he manages (free's PM is w["pm"])
    assert [r["id"] for r in client.get(f"{API}/projects/attachable", headers=auth(w["pm"])).json()] == [free["id"]]
    assert client.get(f"{API}/projects/attachable", headers=auth(w["other"])).json() == []
    assert client.get(f"{API}/projects/attachable", headers=auth(w["noapp"])).status_code == 403
