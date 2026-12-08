"""One-click file sharing between R&D and BD on a requirement (2026-12-01).

R&D › Requirement › Documents: "Share with BD" lists an R&D file under the record's Internal
Documents in CRM; only the sharer or the R&D head takes it back. CRM Documents: "Share with R&D"
gives R&D an inquiry file — any time once the record was sent to R&D, refused before."""
from app.modules.crm.models.document import CrmDocument
from app.tests.test_cov_crm_quotations_rnd import make_inquiry, make_rnd_heads, send_tor, tor_env  # noqa: F401 — fixture
from app.tests.test_crm_quotation_documents import sp  # noqa: F401 — fixture
from app.tests.test_idor_rnd_electrical import auth, make_user

WORK = "/api/v1/rnd/requirement-work"
CRM_DOCS = "/api/v1/crm/documents"


def _doc(db, inq, **kw):
    d = CrmDocument(related_module="inquiry", related_id=inq.id, file_path="x/f.pdf", sharepoint_path=f"x/{kw['file_name']}",
                    org_id=inq.org_id, **kw)
    db.add(d)
    db.commit()
    return d


def test_rnd_shares_file_with_bd_and_takes_it_back(client, db, tor_env):
    bd = make_user(db, "share.bd@premnathrail.com", apps=("crm",))
    head = make_user(db, "share.head@premnathrail.com")
    engineer = make_user(db, "share.eng@premnathrail.com")
    make_rnd_heads(db, head)
    inq = make_inquiry(db, bd, uid="INQ-20261201-0001")
    assert send_tor(client, inq.id, bd).status_code == 200
    rnd_file = _doc(db, inq, folder_type="rnd", related_sub_module="rnd_requirement", doc_category="rnd_document", file_name="calc.pdf")
    bd_file = _doc(db, inq, folder_type="internal", file_name="bd.pdf", shared_via_tor=True)

    r = client.post(f"{WORK}/documents/{bd_file.id}/share-with-bd", headers=auth(head))
    assert r.status_code == 409 and "already in CRM" in r.json()["detail"]

    assert client.post(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(head)).status_code == 200
    db.refresh(rnd_file)
    assert rnd_file.shared_with_bd_at is not None and rnd_file.shared_with_bd_by_id == head.id
    listed = client.get(f"{WORK}/inquiry/{inq.id}/all-documents", headers=auth(head)).json()
    row = next(d for d in listed if d["id"] == rnd_file.id)
    assert row["shared_with_bd"] is True and row["can_unshare_bd"] is True
    # BD sees it in the CRM document list with the flag the CRM screen filters on.
    crm_rows = client.get(CRM_DOCS, params={"related_module": "inquiry", "related_id": inq.id}, headers=auth(bd)).json()
    assert any(d["id"] == rnd_file.id and d["shared_with_bd_at"] for d in crm_rows)

    r = client.post(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(head))
    assert r.status_code == 409 and "already shared" in r.json()["detail"]
    r = client.delete(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(engineer))
    assert r.status_code in (403, 404)
    assert client.delete(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(head)).status_code == 200
    db.refresh(rnd_file)
    assert rnd_file.shared_with_bd_at is None


def test_share_with_bd_needs_the_explicit_tick(client, db, tor_env):
    """2026-12-08: Share with BD is an explicit-only permission — an R&D engineer without the
    tick can't share (button hidden, server refuses); the head always can."""
    from app.core.permission_registry import can_feature
    bd = make_user(db, "share3.bd@premnathrail.com", apps=("crm",))
    head = make_user(db, "share3.head@premnathrail.com")
    engineer = make_user(db, "share3.eng@premnathrail.com")
    make_rnd_heads(db, head)
    inq = make_inquiry(db, bd, uid="INQ-20261208-0001")
    assert send_tor(client, inq.id, bd).status_code == 200
    rnd_file = _doc(db, inq, folder_type="rnd", related_sub_module="rnd_requirement", doc_category="rnd_document", file_name="calc3.pdf")

    assert not can_feature(engineer, "rnd", "requirements", "share_bd", "submit")
    r = client.post(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(engineer))
    assert r.status_code == 403
    db.refresh(rnd_file)
    assert rnd_file.shared_with_bd_at is None
    assert client.post(f"{WORK}/documents/{rnd_file.id}/share-with-bd", headers=auth(head)).status_code == 200


def test_bd_shares_file_with_rnd_any_time_after_send(client, db, tor_env):
    bd = make_user(db, "share2.bd@premnathrail.com", apps=("crm",))
    head = make_user(db, "share2.head@premnathrail.com")
    make_rnd_heads(db, head)
    inq = make_inquiry(db, bd, uid="INQ-20261201-0002")
    f = _doc(db, inq, folder_type="client", doc_category="Drawing", file_name="drg.pdf")

    r = client.post(f"{CRM_DOCS}/{f.id}/share-with-rnd", headers=auth(bd))
    assert r.status_code == 409 and "hasn't been sent to R&D" in r.json()["detail"]

    assert send_tor(client, inq.id, bd).status_code == 200
    r = client.post(f"{CRM_DOCS}/{f.id}/share-with-rnd", headers=auth(bd))
    assert r.status_code == 200 and r.json()["shared_via_tor"] is True
    listed = client.get(f"{WORK}/inquiry/{inq.id}/all-documents", headers=auth(head)).json()
    assert any(d["id"] == f.id and d["group"] == "crm" for d in listed)
    r = client.post(f"{CRM_DOCS}/{f.id}/share-with-rnd", headers=auth(bd))
    assert r.status_code == 409 and "already shared" in r.json()["detail"]
