"""Security review 2026-11-26, AZA-9 remainder - CRM "assigned" data scope matches people by user id.

Tender.bd_owner, Inquiry.followup_assigned_to and Activity.assigned_to were matched by display name, so two
users called the same (or a user renamed to a colleague's name) shared each other's records. Now the paired
id column (bd_owner_id / followup_assigned_to_id / assigned_to_id) decides; the name is only a fallback while
the id is empty (legacy rows). Writes fill the id from an exact, unambiguous active-user match.
"""
from datetime import datetime, timezone

from app.auth.jwt_handler import create_access_token
from app.core.data_scope import in_scope
from app.modules.crm.models.activity import Activity
from app.modules.crm.models.inquiry import Inquiry
from app.modules.crm.models.organization import Organization, OrgContact
from app.modules.crm.models.tender import Tender
from app.modules.main.models.role import Role
from app.modules.main.models.user import User

API = "/api/v1/crm"
FULL = ["crm:*:*"]


def _user(db, email, name):
    u = User(email=email, name=name, role="user", is_active=True, granular_permissions=list(FULL))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _assigned_scope(db, u):
    role = Role(name=f"CRM assigned {u.id}", permissions=FULL, data_scopes={"crm": "assigned"})
    db.add(role)
    db.commit()
    u.roles = [role]
    db.commit()


def _ids(resp):
    assert resp.status_code == 200, resp.text
    return {r["id"] for r in resp.json()}


def _seed(db):
    """Carol creates everything. Two different people are both called 'Sam Patel'; Dana has a unique name."""
    carol = _user(db, "idscope.carol@premnathrail.com", "Carol Creator")
    sam_a = _user(db, "idscope.sam.a@premnathrail.com", "Sam Patel")
    sam_b = _user(db, "idscope.sam.b@premnathrail.com", "Sam Patel")
    dana = _user(db, "idscope.dana@premnathrail.com", "Dana Legacy")
    for u in (sam_a, sam_b, dana):
        _assigned_scope(db, u)
    org = Organization(name="Id scope org", created_by_id=carol.id)
    db.add(org)
    db.flush()
    contact = OrgContact(org_id=org.id, name="Id scope contact", created_at=datetime.now(timezone.utc))
    db.add(contact)
    db.flush()
    rows = {"org": org.id, "contact": contact.id}
    rows["tnd_b"] = Tender(universal_id="TND-IDS-B", org_id=org.id, created_by_id=carol.id,
                           bd_owner="Sam Patel", bd_owner_id=sam_b.id)
    rows["tnd_legacy"] = Tender(universal_id="TND-IDS-L", org_id=org.id, created_by_id=carol.id, bd_owner="dana legacy")
    rows["inq_b"] = Inquiry(universal_id="INQ-IDS-B", org_id=org.id, created_by_id=carol.id, bd_owner="Carol Creator",
                            followup_assigned_to="Sam Patel", followup_assigned_to_id=sam_b.id)
    rows["inq_legacy"] = Inquiry(universal_id="INQ-IDS-L", org_id=org.id, created_by_id=carol.id, bd_owner="Carol Creator",
                                 followup_assigned_to=" Dana Legacy ")
    rows["inq_parent"] = Inquiry(universal_id="INQ-IDS-P", org_id=org.id, created_by_id=carol.id, bd_owner="Carol Creator")
    db.add_all([rows["tnd_b"], rows["tnd_legacy"], rows["inq_b"], rows["inq_legacy"], rows["inq_parent"]])
    db.flush()
    parent = rows["inq_parent"]
    rows["act_b"] = Activity(activity_type="Follow-up", org_id=org.id, related_module="inquiry", related_id=parent.id,
                             created_by_id=carol.id, assigned_to="Sam Patel", assigned_to_id=sam_b.id)
    rows["act_legacy"] = Activity(activity_type="Follow-up", org_id=org.id, related_module="inquiry", related_id=parent.id,
                                  created_by_id=carol.id, assigned_to="Dana Legacy")
    db.add_all([rows["act_b"], rows["act_legacy"]])
    db.commit()
    return carol, sam_a, sam_b, dana, rows


def test_tender_bd_owner_matches_by_id_not_same_name(client, db):
    _, sam_a, sam_b, dana, r = _seed(db)
    assert _ids(client.get(f"{API}/tenders", headers=_auth(sam_b))) == {r["tnd_b"].id}
    assert _ids(client.get(f"{API}/tenders", headers=_auth(sam_a))) == set()
    assert client.get(f"{API}/tenders/{r['tnd_b'].id}", headers=_auth(sam_a)).status_code == 403
    assert client.get(f"{API}/tenders/{r['tnd_b'].id}", headers=_auth(sam_b)).status_code == 200
    # Legacy row (id still empty) keeps matching by name, case-insensitive.
    assert _ids(client.get(f"{API}/tenders", headers=_auth(dana))) == {r["tnd_legacy"].id}
    assert client.get(f"{API}/tenders/{r['tnd_legacy'].id}", headers=_auth(sam_a)).status_code == 403


def test_inquiry_followup_assignee_matches_by_id_not_same_name(client, db):
    _, sam_a, sam_b, dana, r = _seed(db)
    assert _ids(client.get(f"{API}/inquiries", headers=_auth(sam_b))) == {r["inq_b"].id}
    assert _ids(client.get(f"{API}/inquiries", headers=_auth(sam_a))) == set()
    assert client.get(f"{API}/inquiries/{r['inq_b'].id}", headers=_auth(sam_a)).status_code == 403
    assert _ids(client.get(f"{API}/inquiries", headers=_auth(dana))) == {r["inq_legacy"].id}


def test_activity_assignee_matches_by_id_not_same_name(client, db):
    _, sam_a, sam_b, dana, r = _seed(db)
    assert in_scope(db, sam_b, r["act_b"]) and not in_scope(db, sam_a, r["act_b"])
    assert in_scope(db, dana, r["act_legacy"]) and not in_scope(db, sam_a, r["act_legacy"])
    assert r["act_b"].id in _ids(client.get(f"{API}/activities", headers=_auth(sam_b)))
    assert r["act_b"].id not in _ids(client.get(f"{API}/activities", headers=_auth(sam_a)))
    assert r["act_legacy"].id in _ids(client.get(f"{API}/activities", headers=_auth(dana)))
    assert r["act_legacy"].id not in _ids(client.get(f"{API}/activities", headers=_auth(sam_a)))
    # PATCH on a follow-up assigned to someone else by id is refused.
    resp = client.patch(f"{API}/activities/{r['act_b'].id}", json={"status": "Done"}, headers=_auth(sam_a))
    assert resp.status_code == 403, resp.text


def test_writes_fill_the_id_columns(client, db):
    carol, sam_a, sam_b, dana, r = _seed(db)
    h = _auth(carol)
    # Tender: the BD owner is the logging user.
    t = client.post(f"{API}/tenders", json={"org_id": r["org"], "lead_source": "GeM"}, headers=h)
    assert t.status_code == 201, t.text
    assert db.get(Tender, t.json()["id"]).bd_owner_id == carol.id
    assert t.json()["bd_owner_id"] == carol.id
    # Inquiry follow-up assignee: unique name -> id; ambiguous name -> id stays empty, text kept.
    body = {"org_id": r["org"], "org_contact_id": r["contact"], "lead_source": "Direct"}
    i1 = client.post(f"{API}/inquiries", json={**body, "followup_assigned_to": "dana legacy"}, headers=h)
    assert i1.status_code == 201, i1.text
    assert i1.json()["followup_assigned_to_id"] == dana.id
    i2 = client.post(f"{API}/inquiries", json={**body, "followup_assigned_to": "Sam Patel"}, headers=h)
    assert i2.status_code == 201, i2.text
    assert i2.json()["followup_assigned_to"] == "Sam Patel" and i2.json()["followup_assigned_to_id"] is None
    # Editing the assignee re-resolves the id; clearing it clears the id.
    u = client.patch(f"{API}/inquiries/{i2.json()['id']}", json={"followup_assigned_to": "Carol Creator"}, headers=h)
    assert u.status_code == 200, u.text
    db.expire_all()
    assert db.get(Inquiry, i2.json()["id"]).followup_assigned_to_id == carol.id
    u = client.patch(f"{API}/inquiries/{i2.json()['id']}", json={"followup_assigned_to": None}, headers=h)
    assert u.status_code == 200, u.text
    db.expire_all()
    assert db.get(Inquiry, i2.json()["id"]).followup_assigned_to_id is None
    # Follow-up activities.
    act = {"activity_type": "Call", "org_id": r["org"], "related_module": "inquiry", "related_id": r["inq_parent"].id}
    a = client.post(f"{API}/activities", json={**act, "assigned_to": "Dana Legacy"}, headers=h)
    assert a.status_code == 201, a.text
    assert a.json()["assigned_to_id"] == dana.id
    amb = client.post(f"{API}/activities", json={**act, "assigned_to": "Sam Patel"}, headers=h)
    assert amb.status_code == 201 and amb.json()["assigned_to_id"] is None
    p = client.patch(f"{API}/activities/{amb.json()['id']}", json={"assigned_to": "Dana Legacy"}, headers=h)
    assert p.status_code == 200, p.text
    assert p.json()["assigned_to_id"] == dana.id
