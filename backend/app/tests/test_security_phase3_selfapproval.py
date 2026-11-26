"""Security review 2026-11-26, Phase 3 (self-approval / self-escalation):

  AZC-1  Design: with no team set up nobody is head; only an admin names the team (and nobody names themself head)
  AZC-2  R&D task approval cannot be decided by the person who asked for it
  AZC-3  Design ECR: the raiser cannot decide it or create its ECN; an empty board is refused when one is configured
  AZC-8  Technical Offer cannot be released by its uploader; with no R&D head named nobody is head
  AZA-8  HR exit / move: a non-admin cannot name themself the handover person
  AZA-9  CRM "assigned" scope matches inquiry owners by user id (name only while the id is empty); no self-rename
  AZA-10 Plant user assignments: only an admin changes an admin's assignment, and every change is audited
  AZA-12 HR: nobody verifies / uploads / deletes documents on their own record; HR-Only files stay hidden from the owner
"""
import pytest

from app.core.data_scope import in_scope
from app.modules.crm.models.inquiry import Inquiry
from app.modules.crm.models.organization import Organization
from app.modules.design.access import is_head, is_head_for_decision
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.modules.rnd.models.technical_offer import RndTechnicalOffer
from app.modules.rnd.models.task_approval import RndTaskApproval
from app.modules.rnd.services import requirement_access as ra
from app.modules.rnd.services import task_approvals
from app.tests.test_cov_design_support import (
    API as DESIGN, auth as d_auth, fake_sharepoint, make_team, make_user as d_user, released_doc, set_team,
)
from app.tests.test_cov_hr_lifecycle import LC, leaver_world, masters, raise_exit, complete  # noqa: F401 — fixtures
from app.tests.test_cov_hr_support import HR, hdr, make_user as hr_user  # noqa: F401
from app.tests.test_cov_crm_quotations_rnd import auth as crm_auth, make_user as crm_user, tor_env  # noqa: F401 — fixture
from app.tests.test_rnd_intake import _accept, _setup as intake_setup
from app.tests.test_rnd_requirement_work import WORK, _new_task, _setup, make_rnd_head
from app.tests.test_rnd_technical_offers import _docx, _upload, join_offer_team, store  # noqa: F401 — fixture
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture


# ── AZC-1: Design team ──────────────────────────────────────────────────────

def test_empty_design_team_nobody_is_head_and_only_admin_sets_it_up(client, db):
    team = make_team(db)
    me, admin = team["author"], team["admin"]
    assert is_head(db, me) is False and is_head_for_decision(db, me) is False
    assert is_head(db, admin) is True and is_head_for_decision(db, admin) is False   # admin sets up; admin never decides
    body = client.get(f"{DESIGN}/settings/me", headers=d_auth(me)).json()
    assert body["is_head"] is False and body["team_configured"] is False

    # An ordinary user cannot name themself head of an empty team.
    r = client.put(f"{DESIGN}/settings", json={"team": [{"user_id": me.id, "role": "head"}]}, headers=d_auth(me))
    assert r.status_code == 403 and "No Design team is set up" in r.json()["detail"] and "admin" in r.json()["detail"]
    assert client.get(f"{DESIGN}/settings/me", headers=d_auth(me)).json()["team_configured"] is False

    # Head-only actions say who to ask while no team exists.
    r = client.post(f"{DESIGN}/library/standards", json={"body": "IS", "code": "IS 1", "title": "Rail standard"}, headers=d_auth(me))
    assert r.status_code == 403 and "No Design team is set up" in r.json()["detail"]
    # An admin is not blocked from setting the team up.
    set_team(client, team, {"approver": "head", "author": "designer"})
    assert is_head(db, team["approver"]) is True and is_head_for_decision(db, team["approver"]) is True


def test_design_settings_tick_holder_cannot_appoint_themself_head(client, db):
    team = make_team(db)
    tick = d_user(db, "p3.tick@premnathrail.com", grants=["design:settings:edit"])
    team["tick"] = tick
    # Empty team: a Settings-Edit tick alone is not enough.
    r = client.put(f"{DESIGN}/settings", json={"team": [{"user_id": tick.id, "role": "head"}]}, headers=d_auth(tick))
    assert r.status_code == 403 and "No Design team is set up" in r.json()["detail"]
    set_team(client, team, {"approver": "head", "tick": "designer"})
    # Team exists: the tick holder may edit but never promote themself.
    rows = [{"user_id": team["approver"].id, "role": "head"}, {"user_id": tick.id, "role": "head"}]
    r = client.put(f"{DESIGN}/settings", json={"team": rows}, headers=d_auth(tick))
    assert r.status_code == 403 and "can't name yourself Design head" in r.json()["detail"]
    rows = [{"user_id": team["approver"].id, "role": "head"}, {"user_id": tick.id, "role": "reviewer"}]
    assert client.put(f"{DESIGN}/settings", json={"team": rows}, headers=d_auth(tick)).status_code == 200
    # The current head can appoint a second head.
    rows = [{"user_id": team["approver"].id, "role": "head"}, {"user_id": tick.id, "role": "head"}]
    assert client.put(f"{DESIGN}/settings", json={"team": rows}, headers=d_auth(team["approver"])).status_code == 200


# ── AZC-3: ECR raiser / empty board / ECN ───────────────────────────────────

def _user(db, email, grants=(), role="user", **fields):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants), **fields)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _ecr(client, user, doc):
    r = client.post(f"{DESIGN}/change-requests", json={
        "title": "Hole misaligned", "source": "production", "reason": "Bolt holes 2 mm off", "proposed_change": "Move holes",
        "items": [{"document_id": doc["id"]}]}, headers=d_auth(user))
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def heads(db, client, fake_sharepoint):
    team = make_team(db)
    set_team(client, team, {"author": "designer", "checker": "head", "approver": "head"})
    return team


def test_ecr_raiser_cannot_decide_or_create_ecn(client, heads):
    team = heads
    doc = released_doc(client, team)
    ecr = _ecr(client, team["checker"], doc)                      # a Design head raises the ECR
    base = f"{DESIGN}/change-requests/{ecr['id']}"
    assert client.post(f"{base}/impact", json={"impact_summary": "Two frames"}, headers=d_auth(team["author"])).status_code == 200
    r = client.post(f"{base}/decide", json={"decision": "approved"}, headers=d_auth(team["checker"]))
    assert r.status_code == 403 and "You raised" in r.json()["detail"] and "second Design head" in r.json()["detail"]
    detail = client.get(base, headers=d_auth(team["checker"])).json()
    assert "decide" not in detail["allowed_actions"]
    r = client.post(f"{base}/decide", json={"decision": "approved"}, headers=d_auth(team["approver"]))
    assert r.status_code == 200 and r.json()["status"] == "approved"
    # The raiser cannot carry the change through either.
    detail = client.get(base, headers=d_auth(team["checker"])).json()
    assert "create_ecn" not in detail["allowed_actions"]
    r = client.post(f"{base}/ecn", json={}, headers=d_auth(team["checker"]))
    assert r.status_code == 403 and "You raised" in r.json()["detail"]
    r = client.post(f"{base}/ecn", json={}, headers=d_auth(team["approver"]))
    assert r.status_code == 200, r.text


def test_empty_board_refused_when_a_board_is_configured(client, heads):
    team = heads
    doc = released_doc(client, team)
    assert client.put(f"{DESIGN}/settings", json={"change_board_member_ids": [team["checker"].id]}, headers=d_auth(team["admin"])).status_code == 200
    ecr = _ecr(client, team["author"], doc)
    base = f"{DESIGN}/change-requests/{ecr['id']}"
    r = client.post(f"{base}/impact", json={"impact_summary": "Minor", "board_member_ids": []}, headers=d_auth(team["author"]))
    assert r.status_code == 400 and "empty board" in r.json()["detail"] and "Settings" in r.json()["detail"]
    # Leaving the board field out uses the configured board, which then must vote before the head decides.
    assert client.post(f"{base}/impact", json={"impact_summary": "Minor"}, headers=d_auth(team["author"])).status_code == 200
    r = client.post(f"{base}/decide", json={"decision": "approved"}, headers=d_auth(team["approver"]))
    assert r.status_code == 409 and "Waiting for the change board" in r.json()["detail"]


# ── AZC-2: R&D task approval by the requester ───────────────────────────────

def test_requester_cannot_decide_own_task_approval(client, db, tor_env):
    bd, head, eng, other, inq = _setup(client, db)
    task_id = _new_task(client, inq, head, head).json()["id"]      # the head holds the task and asks for approval
    out = client.post(f"{WORK}/tasks/{task_id}/approvals", data={"request": "Use EN8 for axle"}, headers=crm_auth(head)).json()
    approval_id = out["approvals"][0]["id"]
    r = client.post(f"{WORK}/approvals/{approval_id}/decide", json={"decision": "approve"}, headers=crm_auth(head))
    assert r.status_code == 403 and "You asked for this approval" in r.json()["detail"]
    assert db.get(RndTaskApproval, approval_id).status == "pending"
    # Withdrawing remains the requester's way out.
    r = client.post(f"{WORK}/approvals/{approval_id}/withdraw", headers=crm_auth(head))
    assert r.status_code == 200 and r.json()["approvals"][-1]["status"] == "withdrawn"


def test_task_approval_service_refuses_requester():
    from fastapi import HTTPException
    from types import SimpleNamespace
    row = SimpleNamespace(status="pending", requested_by_id=7)
    with pytest.raises(HTTPException) as e:
        task_approvals.decide(row, SimpleNamespace(id=7), "approve", None)
    assert e.value.status_code == 403
    task_approvals.decide(row, SimpleNamespace(id=8), "approve", None)
    assert row.status == "approved" and row.decided_by_id == 8


# ── AZC-8: Technical Offer release / no R&D head ────────────────────────────

def _env(client, db):
    bd, head, member, inq = intake_setup(client, db)
    assert _accept(client, inq, head).status_code == 200
    return bd, head, member, inq


def test_uploader_cannot_release_own_technical_offer(client, db, tor_env, store):
    bd, head, member, inq = _env(client, db)
    second = crm_user(db, "p3.head2@premnathrail.com", apps=("rnd",))
    make_rnd_head(db, second)
    offer = _upload(client, inq, head)
    assert offer.status_code == 201, offer.text
    offer = offer.json()
    r = client.post(f"{WORK}/technical-offers/{offer['id']}/release", headers=crm_auth(head))
    assert r.status_code == 403 and "You uploaded Technical Offer" in r.json()["detail"] and "second R&D head" in r.json()["detail"]
    assert db.get(RndTechnicalOffer, offer["id"]).status == "submitted"
    r = client.post(f"{WORK}/technical-offers/{offer['id']}/release", headers=crm_auth(second))
    assert r.status_code == 200 and r.json()["status"] == "released"


def test_no_rnd_head_fails_closed(db):
    rnd_user = hr_user(db, "p3.rnd@premnathrail.com", apps=("rnd",))
    admin = hr_user(db, "p3.rnd.admin@premnathrail.com", apps=("rnd",), role="admin")
    assert ra.is_head(db, rnd_user) is False and ra.is_head_for_decision(db, rnd_user) is False
    assert ra.is_head(db, admin) is True and ra.is_head_for_decision(db, admin) is False
    from app.modules.organization.models.department import Department
    db.add(Department(name="R&D", code="RND-P3", head_user_id=rnd_user.id))
    db.commit()
    assert ra.is_head(db, rnd_user) is True and ra.is_head_for_decision(db, rnd_user) is True


# ── AZA-8: handover to self ─────────────────────────────────────────────────

def test_hr_exit_handover_to_self_refused(client, db, leaver_world):
    w = leaver_world
    r = client.post(f"{LC}/events", json={"event_type": "exit", "user_id": w["leaver"].id, "resignation_date": "2026-09-01",
                                          "last_working_day": "2026-10-31", "exit_type": "resignation", "exit_reason": "Studies",
                                          "handover_to_id": w["hr"].id}, headers=hdr(w["hr"]))
    assert r.status_code == 403 and "name yourself the handover person" in r.json()["detail"]
    ev = raise_exit(client, w)
    r = client.patch(f"{LC}/events/{ev['id']}", json={"handover_to_id": w["hr"].id}, headers=hdr(w["hr"]))
    assert r.status_code == 403 and "name yourself the handover person" in r.json()["detail"]
    r = complete(client, w["hr"], ev["id"], handover_to_id=w["hr"].id)
    assert r.status_code == 403 and "name yourself the handover person" in r.json()["detail"]
    assert db.get(User, w["leaver"].id).is_active is True
    assert complete(client, w["hr"], ev["id"], handover_to_id=w["successor"].id).status_code == 200


# ── AZA-12: own documents ───────────────────────────────────────────────────

def test_hr_user_cannot_verify_upload_or_delete_own_documents(client, db):
    me = hr_user(db, "p3.hr@premnathrail.com")
    peer = hr_user(db, "p3.peer@premnathrail.com")
    docs = {}
    for key, level in (("public", "Public"), ("hr", "HR Only")):
        d = UserDocument(user_id=me.id, document_type="ID Proof", document_name=f"PAN {key}", filename=f"{key}.pdf",
                         sharepoint_path=f"x/{key}.pdf", confidentiality=level, created_by_id=peer.id)
        db.add(d)
        docs[key] = d
    peer_doc = UserDocument(user_id=peer.id, document_type="ID Proof", document_name="PAN", filename="p.pdf", sharepoint_path="x/p.pdf",
                            created_by_id=me.id)
    db.add(peer_doc)
    db.commit()
    base = f"{HR}/employees/{me.id}/documents"
    r = client.post(f"{base}/{docs['public'].id}/verify", json={"status": "verified"}, headers=hdr(me))
    assert r.status_code == 403 and "your own employee record" in r.json()["detail"]
    r = client.post(base, files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")}, data={"document_type": "ID Proof", "document_name": "PAN"},
                    headers=hdr(me))
    assert r.status_code == 403 and "your own employee record" in r.json()["detail"]
    r = client.delete(f"{base}/{docs['public'].id}", headers=hdr(me))
    assert r.status_code == 403 and "your own employee record" in r.json()["detail"]
    # Own list / file hides the HR-Only paper.
    names = {d["document_name"] for d in client.get(base, headers=hdr(me)).json()}
    assert names == {"PAN public"}
    assert client.get(f"{base}/{docs['hr'].id}/content", headers=hdr(me)).status_code == 404
    # Someone else's record is still reachable (HR maintains it) - the guard only closes the self path.
    other = client.post(f"{HR}/employees/{peer.id}/documents/{peer_doc.id}/verify", json={"status": "verified"}, headers=hdr(me))
    assert "your own employee record" not in (other.json().get("detail") or "") if other.status_code != 200 else True
    assert db.get(UserDocument, docs["public"].id) is not None


def test_users_document_upload_to_own_record_refused(client, db):
    me = _user(db, "p3.users@premnathrail.com", ["organization:users.documents:create", "organization:users:view"])
    r = client.post(f"/api/v1/users/{me.id}/documents", files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")},
                    data={"document_type": "ID Proof", "document_name": "PAN"}, headers=hdr(me))
    assert r.status_code == 403 and ("your own record" in r.json()["detail"] or "HR data access" in r.json()["detail"])


# ── AZA-9: CRM assigned scope by id, no self-rename ─────────────────────────

def test_crm_assigned_scope_matches_by_id_and_name_only_when_id_empty(db):
    alice = crm_user(db, "p3.alice@premnathrail.com")
    alice.name = "Alice Rao"
    mallory = crm_user(db, "p3.mallory@premnathrail.com")
    mallory.name = "Alice Rao"                                     # renamed to the colleague's name
    owner = crm_user(db, "p3.owner@premnathrail.com")
    for u in (alice, mallory):
        u.data_access_scopes = {"crm": "assigned"}
    org = Organization(name="P3 Org", created_by_id=owner.id)
    db.add(org)
    db.flush()
    by_id = Inquiry(universal_id="INQ-P3-1", org_id=org.id, created_by_id=owner.id, bd_owner="Alice Rao", bd_owner_id=alice.id)
    legacy = Inquiry(universal_id="INQ-P3-2", org_id=org.id, created_by_id=owner.id, bd_owner="Alice Rao")
    db.add_all([by_id, legacy])
    db.commit()
    assert in_scope(db, alice, by_id) is True and in_scope(db, alice, legacy) is True
    assert in_scope(db, mallory, by_id) is False       # row has an id: the name no longer matches
    assert in_scope(db, mallory, legacy) is True       # legacy row without an id still matches by name


def test_non_admin_cannot_rename_self_but_can_resave_same_name(client, db):
    me = _user(db, "p3.rename@premnathrail.com", ["organization:users:view", "organization:users:edit"])
    r = client.patch(f"/api/v1/users/{me.id}", json={"name": "Somebody Else"}, headers=hdr(me))
    assert r.status_code == 403 and "can't rename your own account" in r.json()["detail"]
    r = client.patch(f"/api/v1/users/{me.id}", json={"name": me.name}, headers=hdr(me))
    assert r.status_code == 200, r.text


# ── AZA-10: plant user assignments ──────────────────────────────────────────

def test_plant_assignment_refuses_admin_target_and_is_audited(client, db):
    from app.modules.organization.models.branch import Branch
    plant = Branch(name="P3 Plant", code="P3P", status="active")
    db.add(plant)
    admin = _user(db, "p3.plantadmin@premnathrail.com", role="admin")
    editor = _user(db, "p3.editor@premnathrail.com", ["organization:branches:view", "organization:branches.user_assignments:view",
                                                      "organization:branches.user_assignments:edit"])
    staff = _user(db, "p3.staff@premnathrail.com")
    db.commit()
    url = f"/api/v1/organization/branches/{plant.id}/user-assignments"
    r = client.post(url, json={"user_id": admin.id, "is_primary_branch": True}, headers=hdr(editor))
    assert r.status_code == 403 and "only another admin can change an admin's plant assignments" in r.json()["detail"]
    r = client.post(url, json={"user_id": staff.id, "is_primary_branch": True}, headers=hdr(editor))
    assert r.status_code == 200, r.text
    aid = r.json()["id"]
    # An admin's own assignment, made by an admin, cannot be edited / removed by the editor.
    r = client.post(url, json={"user_id": admin.id}, headers=hdr(admin))
    assert r.status_code == 200, r.text
    admin_row = r.json()["id"]
    assert client.patch(f"{url}/{admin_row}", json={"is_primary_branch": False}, headers=hdr(editor)).status_code == 403
    assert client.delete(f"{url}/{admin_row}", headers=hdr(editor)).status_code == 403
    assert client.patch(f"{url}/{aid}", json={"is_primary_branch": False}, headers=hdr(editor)).status_code == 200
    assert client.delete(f"{url}/{aid}", headers=hdr(editor)).status_code == 200
    db.expire_all()
    rows = db.query(AuditLog).filter(AuditLog.entity_type == "branch", AuditLog.entity_id == plant.id,
                                     AuditLog.action.like("user_assignment_%")).all()
    mine = {a.action for a in rows if a.performed_by_id == editor.id}
    assert mine == {"user_assignment_added", "user_assignment_updated", "user_assignment_removed"}, mine
    assert not any("user #%d" % admin.id in a.summary and a.performed_by_id == editor.id for a in rows)   # refused calls leave no change
