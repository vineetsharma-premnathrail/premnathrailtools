"""Security review 2026-11-25, Phase 2 (HR / users half):

  AZA-4  Users > Documents follows the owner's HR data access; "HR Only" / "Confidential" files stay with HR, the
         uploader and admins; nobody deletes their own documents
  AZA-5  /hr/registers only serves plants inside the caller's HR data access; Form 12 blanks date of birth, sex and
         address without HR > Employees > Personal details & contact > View (Word needs it)
  AZA-6  Store > Issues viewers (no Finance credit tab) see only their own credit releases and only the position of the
         customer of the open sales order they dispatch against
  AZA-7  presence shows who is viewing a service request / machine only to people whose data scope covers it
"""
from datetime import date

import pytest
from fastapi import HTTPException

from app.auth.jwt_handler import create_access_token
from app.core.config import settings
from app.modules.accounts.models.collections import AccountsCreditRelease
from app.modules.crm.models.organization import Organization
from app.modules.erp.models.project import Project
from app.modules.erp.models.service_request import ServiceRequest
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.modules.main.routes import presence as presence_module
from app.modules.sales.models.order import SalesOrder
from app.tests.test_cov_hr_support import TODAY, make_branch, make_profile

USERS_DOCS = ["organization:users.documents:view", "organization:users.documents:export", "organization:users.documents:delete"]
HR_DOC_VIEW = ["hr:employees:view", "hr:employees.documents:view"]


def _hdr(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _user(db, email, grants=(), role="user", scopes=None, **fields):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, granular_permissions=list(grants), **fields)
    if scopes:
        u.data_access_scopes = dict(scopes)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture(autouse=True)
def _default_scope(monkeypatch):
    monkeypatch.setattr(settings, "DEFAULT_DATA_SCOPE", "assigned")
    for t in ("app.modules.hr.routes.registers.today_ist", "app.modules.hr.services.registers.today_ist"):
        monkeypatch.setattr(t, lambda: TODAY)


# ── AZA-4: Users > Documents ────────────────────────────────────────────────

@pytest.fixture
def docs(db):
    owner = _user(db, "p2.owner@premnathrail.com")
    it = _user(db, "p2.it@premnathrail.com", USERS_DOCS)
    rows = {}
    for key, level in (("public", "Public"), ("conf", "Confidential"), ("hr", "HR Only")):
        d = UserDocument(user_id=owner.id, document_type="ID Proof", document_name=f"PAN {key}", filename=f"{key}.pdf",
                         sharepoint_path=f"x/{key}.pdf", confidentiality=level)
        db.add(d)
        rows[key] = d
    db.commit()
    return {"owner": owner, "it": it, "docs": rows}


def test_it_user_outside_hr_scope_cannot_list_open_or_delete_documents(client, db, docs):
    owner, it, d = docs["owner"], docs["it"], docs["docs"]
    r = client.get(f"/api/v1/users/{owner.id}/documents", headers=_hdr(it))
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    r = client.get(f"/api/v1/users/{owner.id}/documents/{d['public'].id}/content", headers=_hdr(it))
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    r = client.delete(f"/api/v1/users/{owner.id}/documents/{d['public'].id}", headers=_hdr(it))
    assert r.status_code == 403
    r = client.post(f"/api/v1/users/{owner.id}/documents", headers=_hdr(_user(db, "p2.it2@premnathrail.com", ["organization:users.documents:create"])),
                    files={"file": ("a.pdf", b"x", "application/pdf")}, data={"document_type": "ID Proof", "document_name": "PAN"})
    assert r.status_code == 403 and "outside your HR data access" in r.json()["detail"]
    db.expire_all()
    assert db.get(UserDocument, d["public"].id) is not None


def test_in_scope_viewer_without_hr_documents_grant_sees_only_open_files(client, db, docs):
    owner, d = docs["owner"], docs["docs"]
    viewer = _user(db, "p2.scoped@premnathrail.com", USERS_DOCS, scopes={"hr": "organization"})
    names = {x["document_name"] for x in client.get(f"/api/v1/users/{owner.id}/documents", headers=_hdr(viewer)).json()}
    assert names == {"PAN public"}
    for key in ("conf", "hr"):
        r = client.get(f"/api/v1/users/{owner.id}/documents/{d[key].id}/content", headers=_hdr(viewer))
        assert r.status_code == 404 and "HR Only / Confidential" in r.json()["detail"]
        assert client.delete(f"/api/v1/users/{owner.id}/documents/{d[key].id}", headers=_hdr(viewer)).status_code == 404
    db.expire_all()
    assert db.get(UserDocument, d["hr"].id) is not None


def test_hr_documents_grant_or_admin_or_uploader_sees_restricted_files(client, db, docs):
    owner, d = docs["owner"], docs["docs"]
    hr = _user(db, "p2.hrdocs@premnathrail.com", USERS_DOCS + HR_DOC_VIEW, scopes={"hr": "organization"})
    assert len(client.get(f"/api/v1/users/{owner.id}/documents", headers=_hdr(hr)).json()) == 3
    admin = _user(db, "p2.admin@premnathrail.com", role="admin")
    assert len(client.get(f"/api/v1/users/{owner.id}/documents", headers=_hdr(admin)).json()) == 3
    # The uploader keeps their own Confidential upload even without the HR grant.
    viewer = _user(db, "p2.uploader@premnathrail.com", USERS_DOCS, scopes={"hr": "organization"})
    d["conf"].created_by_id = viewer.id
    db.commit()
    names = {x["document_name"] for x in client.get(f"/api/v1/users/{owner.id}/documents", headers=_hdr(viewer)).json()}
    assert names == {"PAN public", "PAN conf"}


def test_employee_sees_own_documents_but_never_hr_only_and_cannot_delete_them(client, db):
    me = _user(db, "p2.self@premnathrail.com", USERS_DOCS)
    mine = [UserDocument(user_id=me.id, document_type="ID Proof", document_name=n, filename="m.pdf", sharepoint_path="x/m.pdf", confidentiality=c)
            for n, c in (("Mine conf", "Confidential"), ("Mine hr", "HR Only"))]
    db.add_all(mine)
    db.commit()
    names = {x["document_name"] for x in client.get(f"/api/v1/users/{me.id}/documents", headers=_hdr(me)).json()}
    assert names == {"Mine conf"}
    r = client.delete(f"/api/v1/users/{me.id}/documents/{mine[0].id}", headers=_hdr(me))
    assert r.status_code == 403 and "own documents" in r.json()["detail"]
    db.expire_all()
    assert db.get(UserDocument, mine[0].id) is not None


# ── AZA-5: HR registers ─────────────────────────────────────────────────────

@pytest.fixture
def plants(db):
    p1, p2 = make_branch(db, "R1"), make_branch(db, "R2")
    emp = _user(db, "p2.worker@premnathrail.com", branch_id=p1.id, date_of_joining=date(2025, 1, 6))
    make_profile(db, emp, branch_id=p1.id, employee_code="W100", date_of_birth=date(1990, 5, 17), gender="male",
                 permanent_address="12 Rail Lane, Pune", employment_type="permanent")
    hr1 = _user(db, "p2.hr1@premnathrail.com", ["hr:reports:view", "hr:reports:print", "hr:reports:export", "hr:employees:view"], branch_id=p1.id,
                scopes={"hr": "plant"})
    hr_all = _user(db, "p2.hrall@premnathrail.com", ["hr:reports:view", "hr:reports:print", "hr:reports:export", "hr:employees:view"],
                   branch_id=p1.id, scopes={"hr": "organization"})
    return {"p1": p1, "p2": p2, "emp": emp, "hr1": hr1, "hr_all": hr_all}


def _generate(client, user, branch, rtype="form12"):
    return client.post("/api/v1/hr/registers", json={"register_type": rtype, "branch_id": branch.id, "year": 2026}, headers=_hdr(user))


def test_registers_refuse_a_plant_outside_the_hr_scope(client, db, plants):
    hr1, hr_all, p1, p2 = plants["hr1"], plants["hr_all"], plants["p1"], plants["p2"]
    ok = _generate(client, hr1, p1)
    assert ok.status_code == 200, ok.text
    bad = _generate(client, hr1, p2)
    assert bad.status_code == 403 and "Plant Plant R2 is outside your HR data access" in bad.json()["detail"]
    rid2 = _generate(client, hr_all, p2).json()["id"]   # organization-wide HR access reaches every plant
    assert client.get(f"/api/v1/hr/registers/{rid2}/preview", headers=_hdr(hr1)).status_code == 403
    assert client.get(f"/api/v1/hr/registers/{rid2}/xlsx", headers=_hdr(hr1)).status_code == 403
    assert client.get("/api/v1/hr/registers", params={"branch_id": p2.id}, headers=_hdr(hr1)).status_code == 403
    listed = client.get("/api/v1/hr/registers", headers=_hdr(hr1)).json()
    assert {r["branch_id"] for r in listed} == {p1.id}
    assert {r["branch_id"] for r in client.get("/api/v1/hr/registers", headers=_hdr(hr_all)).json()} == {p1.id, p2.id}


def test_form12_blanks_personal_columns_without_the_personal_details_grant(client, db, plants):
    p1 = plants["p1"]
    no_personal = _user(db, "p2.nopersonal@premnathrail.com", ["hr:reports:view", "hr:reports:print", "hr:reports:export"], branch_id=p1.id,
                           scopes={"hr": "plant"})
    rid = _generate(client, plants["hr1"], p1).json()["id"]
    row_of = lambda u: next(r for r in client.get(f"/api/v1/hr/registers/{rid}/preview", headers=_hdr(u)).json()["spec"]["sections"][0]["rows"]
                            if r[2] == "W100")
    full = row_of(plants["hr1"])
    assert full[4] == "17-05-1990" and full[6] == "Male" and "Rail Lane" in full[7]
    blank = row_of(no_personal)
    assert blank[4] == blank[5] == blank[6] == blank[7] == ""
    spec = client.get(f"/api/v1/hr/registers/{rid}/preview", headers=_hdr(no_personal)).json()["spec"]
    assert "Personal details & contact" in spec["intro"]
    x = client.get(f"/api/v1/hr/registers/{rid}/xlsx", headers=_hdr(no_personal))
    assert x.status_code == 200 and b"Rail Lane" not in x.content


def test_form12_word_document_needs_the_personal_details_grant(db, plants):
    from app.modules.hr.routes.registers import _target
    from app.modules.hr.models.statutory_register import HrStatutoryRegister

    p1 = plants["p1"]
    row = HrStatutoryRegister(register_type="form12", branch_id=p1.id, year=2026, month=0, revision=0)
    db.add(row)
    db.commit()
    no_personal = _user(db, "p2.nopersonal2@premnathrail.com", ["hr:reports:view", "hr:reports:print"], branch_id=p1.id, scopes={"hr": "plant"})
    with pytest.raises(HTTPException) as e:
        _target(db, row.id, no_personal, False)
    assert e.value.status_code == 403 and "Personal details & contact" in e.value.detail
    assert _target(db, row.id, plants["hr1"], False).entity_id == row.id
    elsewhere = _user(db, "p2.elsewhere@premnathrail.com", ["hr:reports:view", "hr:employees:view"], branch_id=plants["p2"].id,
                       scopes={"hr": "plant"})
    with pytest.raises(HTTPException) as e:
        _target(db, row.id, elsewhere, False)
    assert e.value.status_code == 403 and "outside your HR data access" in e.value.detail


# ── AZA-6: credit position / releases for Store viewers ────────────────────

@pytest.fixture
def credit(db):
    a = Organization(name="Credit Cust A", credit_days=30)
    b = Organization(name="Credit Cust B", credit_days=30)
    db.add_all([a, b])
    db.commit()
    plant, far_plant = make_branch(db, "S1"), make_branch(db, "S2")
    so_a = SalesOrder(customer_id=a.id, status="confirmed", branch_id=plant.id)
    so_far = SalesOrder(customer_id=a.id, status="confirmed", branch_id=far_plant.id)
    db.add_all([so_a, so_far])
    store = _user(db, "p2.store@premnathrail.com", ["store:issues:view"], branch_id=plant.id)
    other = _user(db, "p2.store2@premnathrail.com", ["store:issues:view"], branch_id=far_plant.id)
    finance = _user(db, "p2.fin@premnathrail.com", ["accounts:credit_management:view"])
    rels = {}
    for who, cust, num in ((store, a, "CR-T-1"), (other, b, "CR-T-2")):
        r = AccountsCreditRelease(release_number=num, customer_id=cust.id, checkpoint="dispatch", status="pending_approval",
                                  block_reasons="over limit", request_reason="urgent", requested_by_id=who.id)
        db.add(r)
        rels[num] = r
    db.commit()
    return {"a": a, "b": b, "so_a": so_a, "so_far": so_far, "store": store, "other": other, "finance": finance}


def test_store_viewer_lists_only_own_credit_releases(client, db, credit):
    mine = client.get("/api/v1/accounts/credit/releases", headers=_hdr(credit["store"]))
    assert mine.status_code == 200 and [r["release_number"] for r in mine.json()] == ["CR-T-1"]
    allrows = client.get("/api/v1/accounts/credit/releases", headers=_hdr(credit["finance"]))
    assert sorted(r["release_number"] for r in allrows.json()) == ["CR-T-1", "CR-T-2"]


def test_store_viewer_sees_position_only_for_the_customer_of_the_open_order(client, db, credit):
    url = lambda c: f"/api/v1/accounts/credit/customers/{c.id}"
    store = _hdr(credit["store"])
    r = client.get(url(credit["b"]), params={"checkpoint": "dispatch"}, headers=store)
    assert r.status_code == 403 and "open sales order your dispatch is against" in r.json()["detail"]
    r = client.get(url(credit["b"]), params={"checkpoint": "dispatch", "sales_order_id": credit["so_a"].id}, headers=store)
    assert r.status_code == 403   # the order belongs to another customer
    r = client.get(url(credit["a"]), params={"checkpoint": "dispatch", "sales_order_id": credit["so_a"].id}, headers=store)
    assert r.status_code == 200, r.text
    # An open order of another plant (M-3): refused even though its customer is the same.
    fresh = _user(db, "p2.store3@premnathrail.com", ["store:issues:view"], branch_id=credit["so_a"].branch_id)   # no release of their own
    r = client.get(url(credit["a"]), params={"checkpoint": "dispatch", "sales_order_id": credit["so_far"].id}, headers=_hdr(fresh))
    assert r.status_code == 403 and "outside your Store data access" in r.json()["detail"]
    assert client.get(url(credit["a"]), params={"checkpoint": "dispatch", "sales_order_id": credit["so_a"].id}, headers=_hdr(fresh)).status_code == 200
    # A customer they already raised a release for stays readable.
    assert client.get(url(credit["a"]), params={"checkpoint": "dispatch"}, headers=store).status_code == 200
    assert client.get(url(credit["b"]), params={"checkpoint": "dispatch"}, headers=_hdr(credit["finance"])).status_code == 200


def test_store_viewer_cannot_request_a_release_for_any_customer(client, db, credit):
    r = client.post("/api/v1/accounts/credit/releases", headers=_hdr(credit["other"]),
                    json={"customer_id": credit["a"].id, "checkpoint": "dispatch", "reason": "please"})
    assert r.status_code == 403 and "open sales order your dispatch is against" in r.json()["detail"]


# ── AZA-7: presence follows the record's data scope ────────────────────────

@pytest.fixture
def machine_sr(db):
    creator = _user(db, "p2.sr.creator@premnathrail.com", assigned_apps=["erp"])
    machine = Project(serial_number="P2-PRES-1", created_by_id=creator.id)
    db.add(machine)
    db.flush()
    sr = ServiceRequest(request_number="SR-P2-1", project_id=machine.id, issue_title="x", created_by_id=creator.id)
    db.add(sr)
    db.commit()
    presence_module._presence.clear()
    return {"creator": creator, "machine": machine, "sr": sr}


def test_presence_hidden_from_a_user_whose_scope_excludes_the_record(client, db, machine_sr):
    sr, creator = machine_sr["sr"], machine_sr["creator"]
    outsider = _user(db, "p2.outsider@premnathrail.com", assigned_apps=["erp"])
    client.post("/api/v1/presence/heartbeat", json={"resource_type": "sr", "resource_id": sr.id}, headers=_hdr(creator))
    r = client.get(f"/api/v1/presence/sr/{sr.id}", headers=_hdr(outsider))
    assert r.status_code == 403 and "outside your data access" in r.json()["detail"]
    r = client.post("/api/v1/presence/heartbeat", json={"resource_type": "sr", "resource_id": sr.id}, headers=_hdr(outsider))
    assert r.status_code == 403
    assert outsider.id not in presence_module._presence[f"sr:{sr.id}"]
    # a user whose scope covers the record sees the creator
    member = _user(db, "p2.member@premnathrail.com", assigned_apps=["erp"], scopes={"erp": "organization"})
    viewers = client.get(f"/api/v1/presence/sr/{sr.id}", headers=_hdr(member)).json()
    assert viewers == [{"name": creator.name, "email": creator.email}]


def test_presence_needs_the_service_app_and_ignores_unknown_records(client, db, machine_sr):
    sr = machine_sr["sr"]
    no_app = _user(db, "p2.noapp@premnathrail.com", scopes={"erp": "organization"})
    r = client.get(f"/api/v1/presence/sr/{sr.id}", headers=_hdr(no_app))
    assert r.status_code == 403 and "Service or Projects app" in r.json()["detail"]
    admin = _user(db, "p2.padmin@premnathrail.com", role="admin")
    assert client.get("/api/v1/presence/sr/987654", headers=_hdr(admin)).json() == []
    assert client.post("/api/v1/presence/heartbeat", json={"resource_type": "sr", "resource_id": 987654}, headers=_hdr(admin)).status_code == 204
    assert "sr:987654" not in presence_module._presence


# ── M-2: nobody makes themself someone's reporting manager through HR ──────

@pytest.fixture
def mgr_setup(db):
    p1 = make_branch(db, "M1")
    hr = _user(db, "p2.mhr@premnathrail.com", ["hr:employees:view", "hr:employees:edit", "hr:lifecycle:view", "hr:lifecycle:create",
                                                "hr:lifecycle:edit"], branch_id=p1.id, scopes={"hr": "organization"})
    emp = _user(db, "p2.memp@premnathrail.com", branch_id=p1.id, date_of_joining=date(2025, 1, 6))
    make_profile(db, emp, branch_id=p1.id, employee_code="M200", employment_type="permanent")
    other = _user(db, "p2.mother@premnathrail.com", branch_id=p1.id)
    return {"hr": hr, "emp": emp, "other": other}


def test_hr_user_cannot_name_themself_reporting_manager_on_the_profile(client, db, mgr_setup):
    hr, emp, other = mgr_setup["hr"], mgr_setup["emp"], mgr_setup["other"]
    r = client.patch(f"/api/v1/hr/employees/{emp.id}", json={"reporting_manager_id": hr.id}, headers=_hdr(hr))
    assert r.status_code == 403 and "You cannot make yourself" in r.json()["detail"] and "approvals would come to you" in r.json()["detail"]
    db.expire_all()
    assert db.get(User, emp.id).reporting_manager_id is None
    ok = client.patch(f"/api/v1/hr/employees/{emp.id}", json={"reporting_manager_id": other.id}, headers=_hdr(hr))
    assert ok.status_code == 200, ok.text
    admin = _user(db, "p2.madmin@premnathrail.com", role="admin")
    assert client.patch(f"/api/v1/hr/employees/{emp.id}", json={"reporting_manager_id": admin.id}, headers=_hdr(admin)).status_code == 200


def test_assignment_and_transfer_cannot_route_approvals_to_the_actor(client, db, mgr_setup):
    hr, emp = mgr_setup["hr"], mgr_setup["emp"]
    r = client.post(f"/api/v1/hr/org-assignments/{emp.id}", json={"valid_from": TODAY.isoformat(), "reporting_manager_id": hr.id,
                                                                   "reason": "test"}, headers=_hdr(hr))
    assert r.status_code == 403 and "You cannot make yourself" in r.json()["detail"], r.text
    r = client.post("/api/v1/hr/lifecycle/events", json={"event_type": "transfer", "user_id": emp.id, "to_manager_id": hr.id},
                    headers=_hdr(hr))
    assert r.status_code == 403 and "You cannot make yourself" in r.json()["detail"], r.text
    from app.modules.hr.services.lifecycle import ensure_not_self_manager
    ensure_not_self_manager(db, _user(db, "p2.madmin2@premnathrail.com", role="admin"), 0, emp)  # no manager: nothing to refuse


# ── L-5: register Excel copy keeps formula-looking text as text ────────────

def test_register_xlsx_neutralises_formula_text():
    import io
    from openpyxl import load_workbook
    from app.modules.hr.services.registers import spec_to_xlsx

    spec = {"title": "T", "number": "N", "facts": [("Plant", "=1+1")],
            "sections": [{"heading": "S", "columns": ["Name", "Code"], "rows": [["=HYPERLINK(\"http://x\",\"y\")", "-"], ["@SUM(1)", 5]]}]}
    ws = load_workbook(io.BytesIO(spec_to_xlsx(spec))).active
    cells = [c for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value[:1] in "=@-"]
    assert cells and all(c.data_type == "s" for c in cells)
