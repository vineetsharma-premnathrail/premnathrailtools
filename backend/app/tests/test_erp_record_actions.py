"""Service (erp) record actions, 2026-12-10 edit / delete gaps:
material line edit rules, admin-only permanent delete from the Recycle Bin (reason + audit, refused while
another record points at the item), and the admin correction of an active service contract."""
from datetime import date

from app.auth.jwt_handler import create_access_token
from app.modules.erp.models.project import Project
from app.modules.erp.models.service_contract import ServiceContract, ServiceContractBilling, ServiceContractMachine
from app.modules.erp.models.service_material import ServiceMaterial
from app.modules.erp.models.service_request import ServiceRequest
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User

SR_API = "/api/v1/erp/service-requests"
M_API = "/api/v1/erp/projects"
C_API = "/api/v1/erp/service-contracts"
REASON = "Duplicate entry made by mistake during import"


def make_user(db, email, role="user", perms=("sr_create", "sr_edit", "sr_delete")):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True,
             assigned_apps=["erp", "projects"], erp_permissions=list(perms))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def auth(user):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(user.id), 'email': user.email, 'role': user.role})}"}


def make_machine(db, serial, deleted=False):
    p = Project(serial_number=serial, model_name="RRV", is_deleted=deleted)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def make_sr(db, machine, creator, deleted=False, number=None):
    sr = ServiceRequest(request_number=number or f"SR-{machine.serial_number}", project_id=machine.id, issue_title="Leak",
                        service_type="repair_breakdown", status="open", priority="standard", created_by_id=creator.id,
                        is_deleted=deleted)
    db.add(sr)
    db.commit()
    db.refresh(sr)
    return sr


def overrides(db, action):
    return db.query(AuditLog).filter(AuditLog.action == f"admin_override_{action}").all()


# --- Material line edit ---------------------------------------------------------------

def test_material_edit_changes_quantity_and_refuses_below_issued(client, db):
    u = make_user(db, "rec_mat@premnathrail.com")
    sr = make_sr(db, make_machine(db, "REC-M-1"), u)
    mat = ServiceMaterial(service_request_id=sr.id, material_name="Seal", quantity=2, unit="pcs", qty_issued=0, qty_returned=0)
    db.add(mat)
    db.commit()
    r = client.patch(f"{SR_API}/{sr.id}/materials/{mat.id}", json={"quantity": 5, "description": "Viton"}, headers=auth(u))
    assert r.status_code == 200, r.text
    assert r.json()["quantity"] == 5 and r.json()["description"] == "Viton"
    mat.qty_issued = 3
    db.commit()
    r = client.patch(f"{SR_API}/{sr.id}/materials/{mat.id}", json={"quantity": 1}, headers=auth(u))
    assert r.status_code == 400 and "already issued" in r.text


def test_material_edit_needs_permission(client, db):
    owner = make_user(db, "rec_mat_o@premnathrail.com")
    viewer = make_user(db, "rec_mat_v@premnathrail.com", perms=())
    sr = make_sr(db, make_machine(db, "REC-M-2"), owner)
    mat = ServiceMaterial(service_request_id=sr.id, material_name="Seal", quantity=2, unit="pcs")
    db.add(mat)
    db.commit()
    r = client.patch(f"{SR_API}/{sr.id}/materials/{mat.id}", json={"quantity": 3}, headers=auth(viewer))
    assert r.status_code in (403, 404)


# --- Permanent delete of a service request ------------------------------------------------

def test_sr_purge_refused_for_normal_user(client, db):
    u = make_user(db, "rec_sr_u@premnathrail.com")
    sr = make_sr(db, make_machine(db, "REC-S-1"), u, deleted=True)
    r = client.post(f"{SR_API}/{sr.id}/permanent-delete", json={"override_reason": REASON}, headers=auth(u))
    assert r.status_code == 403
    assert db.get(ServiceRequest, sr.id) is not None


def test_sr_purge_by_admin_needs_reason_then_removes_and_audits(client, db):
    admin = make_user(db, "rec_sr_a@premnathrail.com", role="admin")
    sr = make_sr(db, make_machine(db, "REC-S-2"), admin, deleted=True)
    db.add(ServiceMaterial(service_request_id=sr.id, material_name="Seal", quantity=1, unit="pcs"))
    db.commit()
    sid = sr.id
    r = client.post(f"{SR_API}/{sid}/permanent-delete", json={"override_reason": "short"}, headers=auth(admin))
    assert r.status_code == 422
    r = client.post(f"{SR_API}/{sid}/permanent-delete", json={"override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(ServiceRequest, sid) is None
    assert db.query(ServiceMaterial).filter(ServiceMaterial.service_request_id == sid).count() == 0
    assert any(REASON in (a.summary or "") for a in overrides(db, "purge"))


def test_sr_purge_only_from_recycle_bin(client, db):
    admin = make_user(db, "rec_sr_live@premnathrail.com", role="admin")
    sr = make_sr(db, make_machine(db, "REC-S-3"), admin)
    r = client.post(f"{SR_API}/{sr.id}/permanent-delete", json={"override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 404


def test_sr_purge_refused_when_material_was_on_a_pr(client, db):
    admin = make_user(db, "rec_sr_pr@premnathrail.com", role="admin")
    sr = make_sr(db, make_machine(db, "REC-S-4"), admin, deleted=True)
    db.add(ServiceMaterial(service_request_id=sr.id, material_name="Seal", quantity=1, unit="pcs", pr_id=999))
    db.commit()
    r = client.post(f"{SR_API}/{sr.id}/permanent-delete", json={"override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 409 and "purchase requisition" in r.text


# --- Permanent delete of a machine ---------------------------------------------------------

def test_machine_purge_refused_while_a_service_request_points_at_it(client, db):
    admin = make_user(db, "rec_m_a@premnathrail.com", role="admin")
    m = make_machine(db, "REC-MC-1", deleted=True)
    make_sr(db, m, admin, deleted=True)
    r = client.post(f"{M_API}/{m.id}/permanent-delete", json={"override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 409 and "service request" in r.text


def test_machine_purge_admin_only_and_audited(client, db):
    u = make_user(db, "rec_m_u@premnathrail.com")
    admin = make_user(db, "rec_m_b@premnathrail.com", role="admin")
    m = make_machine(db, "REC-MC-2", deleted=True)
    mid = m.id
    assert client.post(f"{M_API}/{mid}/permanent-delete", json={"override_reason": REASON}, headers=auth(u)).status_code == 403
    r = client.post(f"{M_API}/{mid}/permanent-delete", json={"override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 200, r.text
    db.expire_all()
    assert db.get(Project, mid) is None
    assert overrides(db, "purge")


# --- Admin correction of an active service contract ---------------------------------------

def _active_contract(db, creator, invoiced=False):
    from app.modules.crm.models.organization import Organization
    org = Organization(name=f"Rail Co {creator.id}")
    db.add(org)
    db.flush()
    m = Project(serial_number=f"REC-C-{creator.id}", model_name="RRV", customer_id=org.id)
    db.add(m)
    db.flush()
    c = ServiceContract(contract_number=f"SC-{creator.id}", contract_type="amc", customer_id=org.id, status="active",
                        start_date=date(2026, 1, 1), end_date=date(2026, 12, 31), contract_value=12000, gst_rate=18,
                        billing_frequency="upfront", created_by_id=creator.id)
    c.machines = [ServiceContractMachine(project_id=m.id)]
    c.billing_lines = [ServiceContractBilling(sequence=1, period_start=c.start_date, period_end=c.end_date, amount=12000,
                                              status="invoiced" if invoiced else "planned", due_date=c.start_date)]
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def test_active_contract_edit_refused_for_normal_user(client, db):
    u = make_user(db, "rec_c_u@premnathrail.com", perms=())
    u.erp_permissions = []
    c = _active_contract(db, u)
    r = client.patch(f"{C_API}/{c.id}", json={"terms": "New terms", "override_reason": REASON}, headers=auth(u))
    assert r.status_code in (403, 409)
    db.refresh(c)
    assert c.terms is None


def test_active_contract_admin_edit_with_reason(client, db):
    admin = make_user(db, "rec_c_a@premnathrail.com", role="admin")
    c = _active_contract(db, admin)
    r = client.patch(f"{C_API}/{c.id}", json={"terms": "Corrected terms"}, headers=auth(admin))
    assert r.status_code == 422  # no reason
    r = client.patch(f"{C_API}/{c.id}", json={"terms": "Corrected terms", "override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 200, r.text
    assert r.json()["terms"] == "Corrected terms"
    assert overrides(db, "edit")


def test_active_contract_with_invoiced_period_stays_locked_for_admin(client, db):
    admin = make_user(db, "rec_c_i@premnathrail.com", role="admin")
    c = _active_contract(db, admin, invoiced=True)
    r = client.patch(f"{C_API}/{c.id}", json={"terms": "x", "override_reason": REASON}, headers=auth(admin))
    assert r.status_code == 409 and "invoiced" in r.text
