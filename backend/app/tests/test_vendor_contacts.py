"""Vendor contacts (owner, 2026-12-01): several contact people, each with several phones and emails. The first contact
is copied into contact_name / contact_phone / contact_email; Finance edits of those keep the first contact in step."""
from app.auth.jwt_handler import create_access_token
from app.modules.accounts.models.vendor import Vendor
from app.modules.main.models.user import User

PROC = "/api/v1/p2p/vendors"
FIN = "/api/v1/accounts/vendors"
GRANTS = ["accounts:vendors:view", "accounts:vendors:edit", "p2p:vendors:view", "p2p:vendors:create", "p2p:vendors:edit"]


def _h(db):
    u = User(email="buyer@premnathrail.com", name="Buyer", role="user", is_active=True, granular_permissions=GRANTS)
    db.add(u)
    db.commit()
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


def test_contacts_saved_and_main_copied(client, db):
    h = _h(db)
    body = {"name": "Acme", "referral_type": "direct", "contacts": [
        {"name": " Ravi ", "designation": "Sales", "phones": ["98100", "", "98100", "98200"], "emails": ["ravi@acme.com", "sales@acme.com"]},
        {"name": "", "phones": [], "emails": []},  # blank row dropped
        {"name": "Asha", "phones": ["97000"], "emails": []},
    ]}
    r = client.post(PROC, headers=h, json=body)
    assert r.status_code == 201, r.text
    j = r.json()
    assert [c["name"] for c in j["contacts"]] == ["Ravi", "Asha"]
    assert j["contacts"][0]["phones"] == ["98100", "98200"]
    assert (j["contact_name"], j["contact_phone"], j["contact_email"]) == ("Ravi", "98100", "ravi@acme.com")

    # Removing every contact clears the main contact too.
    r = client.patch(f"{PROC}/{j['id']}", headers=h, json={"contacts": []})
    assert r.status_code == 200 and r.json()["contacts"] == [] and r.json()["contact_name"] is None


def test_bad_contact_refused_with_reason(client, db):
    h = _h(db)
    r = client.post(PROC, headers=h, json={"name": "B", "referral_type": "direct", "contacts": [{"name": "X", "emails": ["not-an-email"]}]})
    assert r.status_code == 422 and "not-an-email" in r.json()["detail"]
    r = client.post(PROC, headers=h, json={"name": "B", "referral_type": "direct", "contacts": [{"name": "", "phones": ["123"]}]})
    assert r.status_code == 422 and "name" in r.json()["detail"]


def test_old_vendor_shows_single_contact_and_finance_edit_syncs(client, db):
    h = _h(db)
    v = Vendor(code="V-OLD", name="Old", gst_registration_type="unregistered", contact_name="Mohan", contact_phone="111", contact_email="m@old.com")
    db.add(v)
    db.commit()
    row = next(x for x in client.get(PROC, headers=h).json() if x["id"] == v.id)
    assert row["contacts"] == [{"name": "Mohan", "designation": None, "phones": ["111"], "emails": ["m@old.com"]}]

    r = client.patch(f"{PROC}/{v.id}", headers=h, json={"contacts": [{"name": "Mohan", "phones": ["111", "222"], "emails": []}, {"name": "Sita", "phones": ["333"]}]})
    assert r.status_code == 200, r.text
    # A Finance edit of the single phone replaces only the first phone of the first contact.
    v.contact_phone = "999"
    db.commit()
    db.refresh(v)
    assert v.contacts[0]["phones"] == ["999", "222"] and v.contacts[1]["name"] == "Sita"
