"""Live approvers (owner, 2026-12-07): an open approval stage follows the CURRENT role / permission / head setup.
Someone removed from the role drops off every waiting approval, someone added joins it, decided stages and stages
an admin reassigned by hand are left alone, and an emptied stage waits for an admin instead of vanishing."""
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.role import Role
from app.modules.organization.models.department import Department
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p.approvals import PR_KEY
from app.tests.test_p2p_requests import _requester, _sqlite_number_series, make_user  # noqa: F401 — fixture re-export


def _stage(name, rule, cfg=None):
    return {"name": name, "approver_rule": rule, "rule_config": cfg or {}, "approval_mode": "any", "conditions": [],
            "skip_if_no_approver": False, "escalate_after_hours": None, "escalation_rule": None, "escalation_config": {}}


def _setup(db, stages):
    admin = make_user(db, "live.admin@premnathrail.com", role="admin")
    engine.save_workflow(db, PR_KEY, {"stages": stages, "is_active": True, "require_permission": False}, admin)
    db.commit()
    return admin


def _open(db, req):
    db.expire_all()
    return sorted((s.sequence, s.approver.name, s.status) for s in req.steps if s.status in ("waiting", "pending"))


def _role_with(db, *users):
    role = Role(name="Purchase team", permissions=[])
    db.add(role)
    db.commit()
    for u in users:
        u.roles.append(role)
    db.commit()
    return role


def test_removed_member_drops_off_and_added_member_joins(db):
    pawan, samiran = make_user(db, "pawan@premnathrail.com"), make_user(db, "samiran@premnathrail.com")
    role = _role_with(db, pawan, samiran)
    _setup(db, [_stage("Purchase team", "role", {"role_id": role.id})])
    req = engine.submit(db, PR_KEY, entity_id=9001, requester=_requester(db), title="PR test", reference="P2P-T-1")
    db.commit()
    assert _open(db, req) == [(1, "pawan", "pending"), (1, "samiran", "pending")]

    pawan.roles.remove(role)  # Role & Permissions: Pawan taken off the role
    db.commit()
    assert _open(db, req) == [(1, "samiran", "pending")]
    log = db.query(AuditLog).filter(AuditLog.action == "approvers_updated").all()
    assert log and "removed pawan" in log[-1].summary

    anil = make_user(db, "anil@premnathrail.com")
    anil.roles.append(role)
    db.commit()
    assert _open(db, req) == [(1, "anil", "pending"), (1, "samiran", "pending")]
    # The new approver can act at once.
    engine.decide(db, req.id, anil, "approve", "ok")
    db.commit()
    assert req.status == "approved"


def test_later_stage_follows_department_head_and_decided_stage_stays(db):
    head1, head2 = make_user(db, "head.one@premnathrail.com"), make_user(db, "head.two@premnathrail.com")
    pawan = make_user(db, "pawan2@premnathrail.com")
    role = _role_with(db, pawan)
    dept = Department(name="R&D", code="RND", head_user_id=head1.id)
    db.add(dept)
    db.commit()
    _setup(db, [_stage("Department head", "department_head"), _stage("Purchase team", "role", {"role_id": role.id})])
    req = engine.submit(db, PR_KEY, entity_id=9002, requester=_requester(db, "r2@premnathrail.com"), title="PR 2")
    db.commit()
    engine.decide(db, req.id, head1, "approve", "fine")
    db.commit()
    dept.head_user_id = head2.id  # stage 1 already approved: stays with head1
    db.commit()
    db.expire_all()
    first = [s for s in req.steps if s.sequence == 1 and s.status == "approved"]
    assert first and first[0].approver_id == head1.id
    assert _open(db, req) == [(2, "pawan2", "pending")]


def test_admin_reassigned_stage_is_pinned_and_empty_stage_waits_for_admin(db):
    pawan, samiran = make_user(db, "pawan3@premnathrail.com"), make_user(db, "samiran3@premnathrail.com")
    outsider = make_user(db, "outsider@premnathrail.com")
    role = _role_with(db, pawan, samiran)
    admin = _setup(db, [_stage("Purchase team", "role", {"role_id": role.id})])
    req = engine.submit(db, PR_KEY, entity_id=9003, requester=_requester(db, "r3@premnathrail.com"), title="PR 3")
    db.commit()
    step = next(s for s in req.steps if s.approver_id == pawan.id)
    engine.reassign_step(db, req.id, step.id, outsider.id, admin, "Pawan on leave")
    db.commit()
    samiran.roles.remove(role)
    db.commit()
    # Pinned by the admin: untouched, the outsider keeps it, Samiran is not removed.
    assert _open(db, req) == [(1, "outsider", "pending"), (1, "samiran3", "pending")]

    # A fresh request: everyone leaves the role -> the step stays (admin reassigns), admin is told once.
    req2 = engine.submit(db, PR_KEY, entity_id=9004, requester=_requester(db, "r4@premnathrail.com"), title="PR 4")
    db.commit()
    pawan.roles.remove(role)
    db.commit()
    assert _open(db, req2) == [(1, "pawan3", "pending")]
    assert 1 in (req2.context or {}).get("_no_approver_seqs", [])
