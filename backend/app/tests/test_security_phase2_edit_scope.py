"""Security review 2026-11-25, Phase 2 (AZC-6 and FIN-4):

  AZC-6  Design, Electrical, Hydraulic & Pneumatic and R&D enforce the role's Edit scope ("<module>:edit",
         Organization > Role & Permissions > Data access) on update / delete / lifecycle routes, not only the
         View scope. With Edit scope = Own a person who may SEE a colleague's record gets 403 with the scope
         named in the message; the owner and a role with a wider Edit scope still change it.
  FIN-4  CRM bulk import no longer overwrites an existing customer organization (GST, address, email) or its
         contacts when the importer's Edit scope for CRM does not cover that organization: the row is skipped
         with a real message and nothing is saved.
"""
import csv
import io
from datetime import datetime, timezone

from app.auth.jwt_handler import create_access_token
from app.modules.crm.models.organization import Organization, OrgContact
from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.rnd.models.document import RndDocument

API = "/api/v1"


def _user(db, email, apps, scopes=None):
    u = User(email=email, name=email.split("@")[0], role="user", is_active=True, assigned_apps=list(apps))
    if scopes is not None:
        u.data_access_scopes = dict(scopes)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _own_edit(module):
    """See everyone's records, change only your own."""
    return {module: "organization", f"{module}:edit": "own"}


def _wide_edit(module):
    return {module: "organization", f"{module}:edit": "organization"}


def _scope_refusal(r, label=None):
    assert r.status_code == 403, r.text
    detail = r.json()["detail"]
    assert "Edit scope" in detail and "Role & Permissions" in detail, detail
    if label:
        assert label in detail, detail


# ── Hydraulic & Pneumatic ────────────────────────────────────────────────

def test_hydraulic_system_update_and_delete_follow_the_edit_scope(client, db):
    HYD = f"{API}/hydraulic"
    owner = _user(db, "p2.hyd.owner@premnathrail.com", ("hydraulic",), _own_edit("hydraulic"))
    peer = _user(db, "p2.hyd.peer@premnathrail.com", ("hydraulic",), _own_edit("hydraulic"))
    wide = _user(db, "p2.hyd.wide@premnathrail.com", ("hydraulic",), _wide_edit("hydraulic"))
    made = client.post(f"{HYD}/systems", json={"name": "Press pack", "system_type": "hydraulic", "status": "in_service"}, headers=_h(owner))
    assert made.status_code == 200, made.text
    sid = made.json()["id"]

    assert client.get(f"{HYD}/systems/{sid}", headers=_h(peer)).status_code == 200  # may see it
    _scope_refusal(client.patch(f"{HYD}/systems/{sid}", json={"name": "Hijacked"}, headers=_h(peer)))
    _scope_refusal(client.delete(f"{HYD}/systems/{sid}", headers=_h(peer)))
    assert client.patch(f"{HYD}/systems/{sid}", json={"name": "Press pack 2"}, headers=_h(owner)).status_code == 200
    assert client.patch(f"{HYD}/systems/{sid}", json={"name": "Press pack 3"}, headers=_h(wide)).status_code == 200


def test_hydraulic_circuit_and_test_changes_follow_the_edit_scope(client, db):
    HYD = f"{API}/hydraulic"
    owner = _user(db, "p2.hyd2.owner@premnathrail.com", ("hydraulic",), _own_edit("hydraulic"))
    peer = _user(db, "p2.hyd2.peer@premnathrail.com", ("hydraulic",), _own_edit("hydraulic"))
    circuit = client.post(f"{HYD}/circuits", json={"title": "Lift circuit"}, headers=_h(owner)).json()
    _scope_refusal(client.patch(f"{HYD}/circuits/{circuit['id']}", json={"title": "x"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{HYD}/circuits/{circuit['id']}/submit", headers=_h(peer)))
    _scope_refusal(client.delete(f"{HYD}/circuits/{circuit['id']}", headers=_h(peer)))
    assert client.patch(f"{HYD}/circuits/{circuit['id']}", json={"title": "Lift circuit B"}, headers=_h(owner)).status_code == 200

    system = client.post(f"{HYD}/systems", json={"name": "Pack", "system_type": "hydraulic", "status": "in_service"}, headers=_h(owner)).json()
    test = client.post(f"{HYD}/tests", json={"title": "Proof", "test_type": "pressure_test", "system_id": system["id"],
                                            "test_pressure_bar": 100}, headers=_h(owner))
    assert test.status_code == 200, test.text
    tid = test.json()["id"]
    _scope_refusal(client.patch(f"{HYD}/tests/{tid}", json={"title": "x"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{HYD}/tests/{tid}/start", headers=_h(peer)))
    _scope_refusal(client.delete(f"{HYD}/tests/{tid}", headers=_h(peer)))


# ── Electrical ───────────────────────────────────────────────────────────

def test_electrical_job_and_child_changes_follow_the_edit_scope(client, db):
    EL = f"{API}/electrical"
    owner = _user(db, "p2.el.owner@premnathrail.com", ("electrical",), _own_edit("electrical"))
    peer = _user(db, "p2.el.peer@premnathrail.com", ("electrical",), _own_edit("electrical"))
    wide = _user(db, "p2.el.wide@premnathrail.com", ("electrical",), _wide_edit("electrical"))
    made = client.post(f"{EL}/jobs", json={"title": "RRV-500 wiring"}, headers=_h(owner))
    assert made.status_code == 200, made.text
    jid = made.json()["id"]

    assert client.get(f"{EL}/jobs/{jid}", headers=_h(peer)).status_code == 200  # may see it
    _scope_refusal(client.patch(f"{EL}/jobs/{jid}", json={"title": "Hijacked"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{EL}/jobs/{jid}/hold", json={"reason": "Not mine"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{EL}/jobs/{jid}/bom", json={"description": "MCB"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{EL}/jobs/{jid}/issues", json={"title": "Loose wire", "description": "x"}, headers=_h(peer)))
    _scope_refusal(client.delete(f"{EL}/jobs/{jid}", headers=_h(peer)))
    assert client.patch(f"{EL}/jobs/{jid}", json={"title": "RRV-500 wiring v2"}, headers=_h(owner)).status_code == 200
    assert client.patch(f"{EL}/jobs/{jid}", json={"title": "RRV-500 wiring v3"}, headers=_h(wide)).status_code == 200


# ── Design ───────────────────────────────────────────────────────────────

def test_design_document_changes_follow_the_edit_scope(client, db):
    DES = f"{API}/design"
    author = _user(db, "p2.des.author@premnathrail.com", ("design",), _own_edit("design"))
    checker = _user(db, "p2.des.checker@premnathrail.com", ("design",))
    approver = _user(db, "p2.des.approver@premnathrail.com", ("design",))
    peer = _user(db, "p2.des.peer@premnathrail.com", ("design",), _own_edit("design"))
    wide = _user(db, "p2.des.wide@premnathrail.com", ("design",), _wide_edit("design"))
    made = client.post(f"{DES}/documents", json={
        "title": "Bogie frame GA", "document_type": "ga_drawing", "discipline": "mechanical",
        "reviewer_id": checker.id, "approver_id": approver.id}, headers=_h(author))
    assert made.status_code == 201, made.text
    did = made.json()["id"]

    assert client.get(f"{DES}/documents/{did}", headers=_h(peer)).status_code == 200  # may see it
    _scope_refusal(client.patch(f"{DES}/documents/{did}", json={"title": "Hijacked"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{DES}/documents/{did}/obsolete", json={"reason": "Not mine"}, headers=_h(peer)))
    _scope_refusal(client.delete(f"{DES}/documents/{did}", headers=_h(peer)))
    assert client.patch(f"{DES}/documents/{did}", json={"title": "Bogie frame GA v2"}, headers=_h(author)).status_code == 200
    # A wider Edit scope passes the scope check (the document's own owner / creator rule may still apply, never the scope).
    r = client.patch(f"{DES}/documents/{did}", json={"title": "Bogie frame GA v3"}, headers=_h(wide))
    assert "Edit scope" not in r.text, r.text


# ── R&D ──────────────────────────────────────────────────────────────────

def _rnd_project(client, owner):
    r = client.post(f"{API}/rnd/projects", json={
        "title": "Bogie test rig", "objective": "Validate", "origin": "new_project",
        "origin_note": "Proposed by R&D head", "attachment_count": 1}, headers=_h(owner))
    assert r.status_code == 200, r.text
    return r.json()


def test_rnd_project_and_document_changes_follow_the_edit_scope(client, db):
    RND = f"{API}/rnd"
    owner = _user(db, "p2.rnd.owner@premnathrail.com", ("rnd",), _own_edit("rnd"))
    peer = _user(db, "p2.rnd.peer@premnathrail.com", ("rnd",), _own_edit("rnd"))
    wide = _user(db, "p2.rnd.wide@premnathrail.com", ("rnd",), _wide_edit("rnd"))
    project = _rnd_project(client, owner)
    pid = project["id"]

    assert client.get(f"{RND}/projects/{pid}", headers=_h(peer)).status_code == 200  # may see it
    _scope_refusal(client.patch(f"{RND}/projects/{pid}", json={"title": "Hijacked"}, headers=_h(peer)))
    _scope_refusal(client.post(f"{RND}/projects/{pid}/stage", json={"stage": "feasibility"}, headers=_h(peer)))
    _scope_refusal(client.put(f"{RND}/projects/{pid}/feasibility", json={"remarks": "x"}, headers=_h(peer)))
    _scope_refusal(client.delete(f"{RND}/projects/{pid}", headers=_h(peer)))
    assert client.patch(f"{RND}/projects/{pid}", json={"title": "Bogie test rig 2"}, headers=_h(owner)).status_code == 200
    assert client.patch(f"{RND}/projects/{pid}", json={"title": "Bogie test rig 3"}, headers=_h(wide)).status_code == 200

    # Files follow the project's Edit scope: upload and delete by someone who may only see it are refused.
    files = {"files": ("spec.pdf", b"%PDF", "application/pdf")}
    _scope_refusal(client.post(f"{RND}/documents", data={"project_id": str(pid), "title": "Spec"}, files=files, headers=_h(peer)))
    doc = RndDocument(project_id=pid, doc_type="other", title="Drawing", file_name="d.pdf", uploaded_by_id=peer.id, uploaded_by_name="Peer")
    db.add(doc)
    db.commit()
    _scope_refusal(client.delete(f"{RND}/documents/{doc.id}", headers=_h(peer)))


# ── CRM bulk import (FIN-4) ──────────────────────────────────────────────

def _csv(*rows):
    from app.modules.crm.routes.bulk_import import _HEADER

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=_HEADER)
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue().encode("utf-8")


def _import(client, who, *rows):
    return client.post(f"{API}/crm/bulk-import", headers=_h(who), files={"file": ("crm.csv", _csv(*rows), "text/csv")})


def _importer(db, email, edit_scope):
    u = User(email=email, name=email.split("@")[0], role="user", is_active=True)
    db.add(u)
    db.commit()
    role = Role(name=f"Importer {email}", permissions=[
        "crm:organizations:view", "crm:organizations:create", "crm:organizations:import",
        "crm:inquiries_tenders:view", "crm:inquiries_tenders:create"],
        data_scopes={"crm": "organization", "crm:edit": edit_scope})
    db.add(role)
    db.commit()
    u.roles = [role]
    db.commit()
    return u


def test_bulk_import_does_not_overwrite_an_organization_outside_the_edit_scope(client, db):
    colleague = _user(db, "p2.imp.colleague@premnathrail.com", ("crm",))
    importer = _importer(db, "p2.imp.own@premnathrail.com", "own")
    theirs = Organization(name="Imp Scope Theirs", org_scope="domestic", country="India", address="Old address",
                          official_email="old@theirs.example", created_by_id=colleague.id)
    db.add(theirs)
    db.commit()
    db.add(OrgContact(org_id=theirs.id, name="Asha Rao", mobile="9000000001", designation="Manager", created_by_id=colleague.id,
                     created_at=datetime.now(timezone.utc)))
    db.commit()

    res = _import(client, importer,
                  {"org_name": "Imp Scope Theirs", "address": "Hijacked address", "official_email": "attacker@evil.example"}).json()
    assert res["organizations_updated"] == 0 and res["rows_skipped"] == 1, res
    msg = res["errors"][0]["message"]
    assert "outside your Edit scope" in msg and "Imp Scope Theirs" in msg and "Role & Permissions" in msg, msg
    # A contact refresh on that organization is refused the same way.
    res = _import(client, importer, {"org_name": "Imp Scope Theirs", "contact_name": "Asha Rao", "contact_mobile": "9000000001",
                                     "contact_designation": "Director"}).json()
    assert res["contacts_updated"] == 0 and res["rows_skipped"] == 1, res
    assert "outside your Edit scope" in res["errors"][0]["message"], res
    db.expire_all()
    org = db.get(Organization, theirs.id)
    assert org.address == "Old address" and org.official_email == "old@theirs.example"
    assert db.query(OrgContact).filter(OrgContact.org_id == theirs.id).one().designation == "Manager"


def test_bulk_import_still_updates_own_orgs_and_wide_edit_scope(client, db):
    colleague = _user(db, "p2.imp2.colleague@premnathrail.com", ("crm",))
    own_importer = _importer(db, "p2.imp2.own@premnathrail.com", "own")
    wide_importer = _importer(db, "p2.imp2.wide@premnathrail.com", "organization")
    mine = Organization(name="Imp Scope Mine", org_scope="domestic", country="India", address="Old", created_by_id=own_importer.id)
    theirs = Organization(name="Imp Scope Shared", org_scope="domestic", country="India", address="Old", created_by_id=colleague.id)
    db.add_all([mine, theirs])
    db.commit()

    res = _import(client, own_importer, {"org_name": "Imp Scope Mine", "address": "New address"}).json()
    assert res["organizations_updated"] == 1 and res["rows_skipped"] == 0, res
    res = _import(client, wide_importer, {"org_name": "Imp Scope Shared", "address": "New address"}).json()
    assert res["organizations_updated"] == 1 and res["rows_skipped"] == 0, res
    db.expire_all()
    assert db.get(Organization, mine.id).address == "New address"
    assert db.get(Organization, theirs.id).address == "New address"


def test_bulk_import_row_without_org_details_is_not_blocked_by_the_edit_scope(client, db):
    colleague = _user(db, "p2.imp3.colleague@premnathrail.com", ("crm",))
    importer = _importer(db, "p2.imp3.own@premnathrail.com", "own")
    theirs = Organization(name="Imp Scope Plain", org_scope="domestic", country="India", address="Old", created_by_id=colleague.id)
    db.add(theirs)
    db.commit()
    # Nothing on the row would change the organization, so the Edit scope has nothing to refuse.
    res = _import(client, importer, {"org_name": "Imp Scope Plain"}).json()
    assert res["rows_skipped"] == 0 and res["organizations_updated"] == 0, res
