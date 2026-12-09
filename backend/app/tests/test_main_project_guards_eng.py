"""A main project only groups sub projects and carries no work (owner, 2026-12-09), so Design, R&D,
the CRM library, Machines, Electrical and Hydraulic never offer it and refuse it on save with the
main-project reason. A normal (sub) project keeps working in every one of them."""
import io

import pytest
from fastapi import BackgroundTasks, HTTPException

from app.core.pew_numbers import link_machine_to_project
from app.modules.erp.models.project import Project as Machine
from app.modules.erp.routes.projects import register_machine
from app.modules.projects.models.project import PmProject
from app.tests.test_cov_crm_quotations_rnd import auth as rnd_auth, tor_env  # noqa: F401 — fixture
from app.tests.test_cov_design_support import (
    API, auth, fake_sharepoint, item, make_team, make_user, set_team,  # noqa: F401 — fixtures
)
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture
from app.tests.test_erp_projects import auth_header, make_user as erp_user
from app.tests.test_rnd_task_board import BOARD, _create, _env

pytestmark = pytest.mark.usefixtures("fake_sharepoint")

ERP = "/api/v1/erp/projects"
MAIN_WORDS = "is a main project"
SUB_WORDS = "Pick one of its sub projects instead"


@pytest.fixture
def team(db):
    return make_team(db)


def _projects(db):
    main = PmProject(project_code="MP-2026-01", name="Metro rolling stock", client_name="DMRC", status="active",
                     project_kind="main")
    sub = PmProject(project_code="PEW-801", name="Metro car 1", client_name="DMRC", status="active")
    db.add_all([main, sub])
    db.commit()
    return main, sub


def _refused(resp):
    assert resp.status_code == 422, resp.text
    detail = resp.json()["detail"]
    assert "MP-2026-01" in detail and MAIN_WORDS in detail and SUB_WORDS in detail, detail
    return detail


# ── Design: picker + every save ───────────────────────────────────────────

def test_design_project_lookup_never_offers_a_main(client, db, team):
    main, sub = _projects(db)
    rows = client.get(f"{API}/lookups/projects", headers=auth(team["author"])).json()
    assert [r["code"] for r in rows] == ["PEW-801"]
    assert client.get(f"{API}/lookups/projects", params={"search": "MP-2026"}, headers=auth(team["author"])).json() == []


def test_design_request_refuses_a_main_and_accepts_a_sub(client, db, team):
    main, sub = _projects(db)
    body = {"title": "Metro bogie design", "source": "internal", "requirement": "Bogie for the metro car", }
    h = auth(team["other"])
    detail = _refused(client.post(f"{API}/requests", json={**body, "pm_project_id": main.id}, headers=h))
    assert "a design request" in detail
    _refused(client.post(f"{API}/requests", json={**body, "order_project_id": main.id}, headers=h))
    ok = client.post(f"{API}/requests", json={**body, "pm_project_id": sub.id}, headers=h)
    assert ok.status_code == 201, ok.text
    # Moving an existing request onto the main is refused too.
    req_id = ok.json()["id"]
    _refused(client.patch(f"{API}/requests/{req_id}", json={"pm_project_id": main.id}, headers=auth(team["admin"])))


def test_bom_refuses_a_main_and_accepts_a_sub(client, db, team):
    main, sub = _projects(db)
    set_team(client, team, {"author": "designer", "checker": "reviewer", "approver": "head"})
    product = item(db, "PRD-1")
    h = auth(team["author"])
    base = {"product_item_id": product.id, "title": "Metro car BOM", "lines": []}
    detail = _refused(client.post(f"{API}/boms", json={**base, "pm_project_id": main.id}, headers=h))
    assert "a BOM" in detail
    _refused(client.post(f"{API}/boms", json={**base, "order_project_id": main.id}, headers=h))
    ok = client.post(f"{API}/boms", json={**base, "pm_project_id": sub.id}, headers=h)
    assert ok.status_code == 201, ok.text
    _refused(client.patch(f"{API}/boms/{ok.json()['id']}", json={"pm_project_id": main.id}, headers=h))


def test_design_document_refuses_a_main(client, db, team):
    main, sub = _projects(db)
    set_team(client, team, {"author": "designer", "checker": "reviewer", "approver": "head"})
    body = {"title": "Bogie frame GA", "document_type": "ga_drawing", "discipline": "mechanical",
            "reviewer_id": team["checker"].id, "approver_id": team["approver"].id}
    h = auth(team["author"])
    detail = _refused(client.post(f"{API}/documents", json={**body, "pm_project_id": main.id}, headers=h))
    assert "a design document" in detail
    assert client.post(f"{API}/documents", json={**body, "pm_project_id": sub.id}, headers=h).status_code == 201


def test_ecr_ecn_and_submission_refuse_a_main(client, db, team):
    main, sub = _projects(db)
    set_team(client, team, {"author": "designer", "checker": "reviewer", "approver": "head"})
    h = auth(team["author"])
    ecr = client.post(f"{API}/change-requests", json={
        "title": "Change the bogie", "reason": "Customer asked", "proposed_change": "Longer frame", "pm_project_id": main.id}, headers=h)
    assert "an ECR" in _refused(ecr)
    ecn = client.post(f"{API}/change-notices", json={"title": "Bogie frame change", "pm_project_id": main.id}, headers=h)
    assert "an ECN" in _refused(ecn)
    sub_resp = client.post(f"{API}/submissions", json={"customer_name": "DMRC", "pm_project_id": main.id}, headers=h)
    assert "a customer submission" in _refused(sub_resp)


# ── R&D ────────────────────────────────────────────────────────────────────

def test_rnd_task_picker_and_create_refuse_a_main(client, db, tor_env):  # noqa: F811
    bd, head, member, other, inq, project = _env(client, db)
    main, sub = _projects(db)
    rows = client.get(f"{BOARD}/pm-project-options", headers=rnd_auth(head)).json()
    assert [r["project_code"] for r in rows] == ["PEW-801"]
    assert client.get(f"{BOARD}/pm-project-options", params={"q": "MP-2026"}, headers=rnd_auth(head)).json() == []
    resp = _create(client, head, type="project", pm_project_id=str(main.id), assignee=member)
    detail = _refused(resp)
    assert "an R&D task" in detail
    assert _create(client, head, type="project", pm_project_id=str(sub.id), assignee=member).status_code == 200


def test_rnd_document_upload_refuses_a_main(client, db, tor_env, monkeypatch):  # noqa: F811
    bd, head, member, other, inq, project = _env(client, db)
    main, sub = _projects(db)
    resp = client.post("/api/v1/rnd/documents", headers=rnd_auth(head),
                       data={"pm_project_id": str(main.id), "title": "Notes", "doc_type": "other"},
                       files=[("files", ("n.pdf", b"%PDF-1.7 x", "application/pdf"))])
    _refused(resp)


# ── CRM library ────────────────────────────────────────────────────────────

def test_library_picker_and_links_never_use_a_main(client, db):
    from app.modules.crm.schemas.library import LibraryLinkIn
    from app.modules.crm.services import library as lib
    main, sub = _projects(db)
    with pytest.raises(HTTPException) as exc:
        lib.validate_links(db, [LibraryLinkIn(link_type="project", link_id=main.id)])
    assert exc.value.status_code == 422 and MAIN_WORDS in exc.value.detail and "a library document" in exc.value.detail
    assert lib.validate_links(db, [LibraryLinkIn(link_type="project", link_id=sub.id)]) == [("project", sub.id)]
    # A link the document already carried is kept as it is (nothing is rewritten silently).
    assert lib.validate_links(db, [LibraryLinkIn(link_type="project", link_id=main.id)],
                              keep={("project", main.id)}) == [("project", main.id)]


def test_library_project_picker_route_hides_a_main(client, db):
    main, sub = _projects(db)
    admin = make_user(db, "mp.lib.admin@premnathrail.com", apps=("crm",), role="admin")
    resp = client.get("/api/v1/crm/library/pickers/projects", headers=auth(admin))
    assert resp.status_code == 200, resp.text
    assert [r["code"] for r in resp.json()] == ["PEW-801"]


# ── Machines ───────────────────────────────────────────────────────────────

def test_machine_never_links_to_a_main(client, db):
    main, sub = _projects(db)
    admin = erp_user(db, "mp.guard.admin@premnathrail.com", role="admin")
    h = auth_header(admin)

    # An explicit link (the New Project form) is refused with the reason.
    with pytest.raises(HTTPException) as exc:
        register_machine(db, BackgroundTasks(), {"serial_number": "PEW-801-01", "pm_project_id": main.id}, admin)
    assert exc.value.status_code == 422 and "machine PEW-801-01" in exc.value.detail and MAIN_WORDS in exc.value.detail
    db.rollback()

    # A serial that continues the main's number would link by number: refused, nothing saved.
    resp = client.post(ERP, json={"serial_number": "MP-2026-01-A"}, headers=h)
    assert resp.status_code == 422 and MAIN_WORDS in resp.json()["detail"], resp.text
    assert db.query(Machine).filter(Machine.serial_number == "MP-2026-01-A").count() == 0

    # A sub project's number still links as before.
    ok = client.post(ERP, json={"serial_number": "PEW-801-A"}, headers=h)
    assert ok.status_code == 201, ok.text
    assert ok.json()["pm_project_id"] == sub.id


def test_link_by_number_helper_refuses_a_main(client, db):
    main, _sub = _projects(db)
    m = Machine(serial_number="MP-2026-01-X")
    db.add(m)
    db.flush()
    with pytest.raises(HTTPException) as exc:
        link_machine_to_project(db, m)
    assert exc.value.status_code == 422 and SUB_WORDS in exc.value.detail
    assert m.pm_project_id is None


def test_machine_import_row_on_a_main_number_is_reported_others_import(client, db):
    main, sub = _projects(db)
    admin = erp_user(db, "mp.guard.import@premnathrail.com", role="admin")
    csv = "serial_number,model_name\nMP-2026-01-B,RRV\nPEW-801-B,RRV\n"
    res = client.post(f"{ERP}/import", headers=auth_header(admin),
                      files={"file": ("m.csv", io.BytesIO(csv.encode()), "text/csv")})
    assert res.status_code == 200, res.text
    data = res.json()
    assert [c["ref"] for c in data["created"]] == ["PEW-801-B"]
    assert len(data["errors"]) == 1 and data["errors"][0]["row"] == 2
    assert "MP-2026-01" in data["errors"][0]["reason"] and "main project" in data["errors"][0]["reason"]
    assert db.query(Machine).filter(Machine.serial_number == "MP-2026-01-B").count() == 0


# ── Electrical + Hydraulic (same project link as Design) ──────────────────

def test_electrical_job_and_hydraulic_system_refuse_a_main(client, db, team):
    main, sub = _projects(db)
    h = auth(team["admin"])
    detail = _refused(client.post("/api/v1/electrical/jobs", json={"title": "Panel wiring", "order_project_id": main.id}, headers=h))
    assert "an electrical job" in detail
    detail = _refused(client.post("/api/v1/hydraulic/systems", json={"name": "Power pack", "order_project_id": main.id}, headers=h))
    assert "a hydraulic system" in detail
    ok = client.post("/api/v1/electrical/jobs", json={"title": "Panel wiring", "order_project_id": sub.id}, headers=h)
    assert ok.status_code == 200, ok.text
    ok = client.post("/api/v1/hydraulic/systems", json={"name": "Power pack", "order_project_id": sub.id}, headers=h)
    assert ok.status_code in (200, 201), ok.text
