"""Security review 2026-11-27, Phase 5: mass-assignment sweep of every update route.

  MA-1  CRM organizations: credit_limit / credit_days / gl_reconciliation_account_id are
        Finance-owned. A CRM editor sending them (create or edit) is refused with the real
        reason; an unchanged value sent back by a form is ignored; a user holding the Accounts
        grant that owns the decision can still set them.
"""
import pytest
from fastapi import HTTPException

from app.auth.jwt_handler import create_access_token
from app.modules.crm.models.organization import Organization
from app.modules.crm.routes.organizations import _ensure_finance_fields
from app.modules.main.models.user import User

API = "/api/v1/crm/organizations"


def _user(db, email, role="user", apps=("crm",), grants=None):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, assigned_apps=list(apps))
    if grants is not None:
        u.granular_permissions = list(grants)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def _org(client, user, name="MA Railway", **extra):
    r = client.post(API, json={"org_scope": "domestic", "org_type": "Customer", "name": name, **extra}, headers=_auth(user))
    return r


# ---------------------------------------------------------------- create
def test_crm_user_cannot_set_credit_terms_on_create(client, db):
    crm = _user(db, "ma.crm1@premnathrail.com")
    r = _org(client, crm, credit_limit=500000, credit_days=90)
    assert r.status_code == 403
    detail = r.json()["detail"]
    assert "Credit limit" in detail and "Credit days" in detail and "Finance" in detail
    assert "Accounts > Credit Management > Approve" in detail
    assert db.query(Organization).filter(Organization.name == "MA Railway").count() == 0


def test_crm_user_cannot_set_receivables_ledger_on_create(client, db):
    crm = _user(db, "ma.crm2@premnathrail.com")
    r = _org(client, crm, gl_reconciliation_account_id=7)
    assert r.status_code == 403
    assert "Receivables ledger" in r.json()["detail"]
    assert "Accounts > Ledgers > Edit" in r.json()["detail"]


def test_normal_create_without_finance_fields_still_works(client, db):
    crm = _user(db, "ma.crm3@premnathrail.com")
    r = _org(client, crm, name="MA Plain Org")
    assert r.status_code == 201
    assert r.json()["credit_limit"] is None


def test_finance_grant_can_set_credit_terms_on_create(client, db):
    fin = _user(db, "ma.fin1@premnathrail.com", grants=["accounts:credit_management:approve"])
    r = _org(client, fin, name="MA Credit Org", credit_limit=250000, credit_days=45)
    assert r.status_code == 201, r.text
    assert r.json()["credit_limit"] == 250000
    assert r.json()["credit_days"] == 45


# ---------------------------------------------------------------- edit
def _own_org(client, db, user, name, **terms):
    """An organization the user created (so the Edit scope allows them to edit it), with Finance terms set directly."""
    org = _org(client, user, name=name).json()
    row = db.get(Organization, org["id"])
    for k, v in terms.items():
        setattr(row, k, v)
    db.commit()
    return org


def test_crm_editor_cannot_raise_credit_limit(client, db):
    crm = _user(db, "ma.crm4@premnathrail.com")
    org = _own_org(client, db, crm, "MA Limit Org", credit_limit=1000, credit_days=30)
    r = client.patch(f"{API}/{org['id']}", json={"credit_limit": 99999999}, headers=_auth(crm))
    assert r.status_code == 403
    assert "Credit limit" in r.json()["detail"]
    db.expire_all()
    assert db.get(Organization, org["id"]).credit_limit == 1000


def test_crm_editor_cannot_change_credit_days_or_ledger(client, db):
    crm = _user(db, "ma.crm5@premnathrail.com")
    org = _own_org(client, db, crm, "MA Days Org", credit_days=30)
    r = client.patch(f"{API}/{org['id']}", json={"credit_days": 365, "gl_reconciliation_account_id": 3}, headers=_auth(crm))
    assert r.status_code == 403
    assert "Credit days" in r.json()["detail"] and "Receivables ledger" in r.json()["detail"]
    db.expire_all()
    row = db.get(Organization, org["id"])
    assert row.credit_days == 30 and row.gl_reconciliation_account_id is None


def test_unchanged_finance_value_resent_by_a_form_is_ignored(client, db):
    crm = _user(db, "ma.crm6@premnathrail.com")
    org = _own_org(client, db, crm, "MA Echo Org", credit_limit=1000, credit_days=30)
    r = client.patch(f"{API}/{org['id']}", json={"name": "MA Echo Org Renamed", "credit_limit": 1000, "credit_days": 30}, headers=_auth(crm))
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "MA Echo Org Renamed"
    assert r.json()["credit_limit"] == 1000


def test_normal_edit_without_finance_fields_still_works(client, db):
    crm = _user(db, "ma.crm7@premnathrail.com")
    org = _org(client, crm, name="MA Edit Org").json()
    r = client.patch(f"{API}/{org['id']}", json={"city": "Jabalpur", "official_phone": "9876543210"}, headers=_auth(crm))
    assert r.status_code == 200, r.text
    assert r.json()["city"] == "Jabalpur"


def test_finance_grant_can_change_credit_limit_on_edit(client, db):
    fin = _user(db, "ma.fin2@premnathrail.com", grants=["accounts:credit_management:approve"])
    org = _own_org(client, db, fin, "MA Fin Edit Org", credit_limit=1000)
    r = client.patch(f"{API}/{org['id']}", json={"credit_limit": 5000}, headers=_auth(fin))
    assert r.status_code == 200, r.text
    assert r.json()["credit_limit"] == 5000


def test_plain_admin_is_not_finance_either(client, db):
    """Approve is a decision action: being admin is not enough (admin is never an approver by role)."""
    admin = _user(db, "ma.admin6@premnathrail.com", role="admin")
    r = _org(client, admin, name="MA Admin Org", credit_limit=1)
    assert r.status_code == 403
    assert "Finance" in r.json()["detail"]


def test_user_without_crm_access_is_still_refused(client, db):
    crm = _user(db, "ma.crm9@premnathrail.com")
    org = _org(client, crm, name="MA NoCrm Org").json()
    outsider = _user(db, "ma.out1@premnathrail.com", apps=())
    r = client.patch(f"{API}/{org['id']}", json={"city": "Delhi"}, headers=_auth(outsider))
    assert r.status_code == 403


def test_other_users_organization_is_still_out_of_edit_scope(client, db):
    owner = _user(db, "ma.crm10@premnathrail.com")
    org = _org(client, owner, name="MA Scope Org").json()
    other = _user(db, "ma.crm11@premnathrail.com")
    r = client.patch(f"{API}/{org['id']}", json={"city": "Delhi"}, headers=_auth(other))
    assert r.status_code == 403
    assert "Edit scope" in r.json()["detail"]


# ---------------------------------------------------------------- helper
def test_helper_allows_ledger_edit_grant_and_refuses_without(db):
    org = Organization(name="Helper Org")
    with_grant = _user(db, "ma.fin3@premnathrail.com", grants=["accounts:ledgers:edit"])
    without = _user(db, "ma.crm8@premnathrail.com")
    _ensure_finance_fields(with_grant, {"gl_reconciliation_account_id": 5}, org)  # no raise
    with pytest.raises(HTTPException) as exc:
        _ensure_finance_fields(without, {"gl_reconciliation_account_id": 5}, org)
    assert exc.value.status_code == 403
    # clearing an already-empty value is not a change
    _ensure_finance_fields(without, {"gl_reconciliation_account_id": None, "credit_limit": None}, org)
