"""Admin replaces the Tally PO of an APPROVED PO (owner, 2026-12-10): Accounts uploaded the wrong Tally PO, the vendor selection is right.
Admin only, remarks required; the PO number, lines and approval stay; the new file's fingerprint is kept; 'sent to vendor' is cleared;
the old file stays on the requisition's history; the purchaser, Accounts and the approvers are told."""
from datetime import datetime, timezone

from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.p2p import po_terms
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.tests.p2p_desk_helpers import TERMS, approve_po, desk_upload, h, mail_stub, send, world
from app.tests.p2p_po_helpers import sharepoint_stub
from app.tests.test_p2p_requests import _sqlite_number_series  # noqa: F401 - autouse fixture

NEW_PDF = b"%PDF-1.4\n%the correct tally po\n"


def _approved(client, db, tag):
    w = world(client, db, tag)
    with mail_stub():
        sent = send(client, w)
    assert sent.status_code == 200, sent.text
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, tally=f"TALLY-WRONG-{tag}")
    assert r.status_code == 200, r.text
    w["po_id"] = r.json()["id"]
    approve_po(client, w, w["po_id"])
    return w


def _replace(client, w, who, tally="TALLY-RIGHT-1", remarks="Wrong rate was printed on the Tally PO", body=NEW_PDF):
    with sharepoint_stub() as calls:
        r = client.post(f"{TERMS}/{w['po_id']}/admin-replace-tally", data={"tally_po_no": tally, "remarks": remarks},
                        files={"file": ("right.pdf", body, "application/pdf")}, headers=h(who))
    r.calls = calls
    return r


def _po(db, w) -> P2PPurchaseOrder:
    db.expire_all()
    return db.get(P2PPurchaseOrder, w["po_id"])


def test_admin_replaces_the_tally_po_of_an_approved_po_with_remarks(client, db):
    w = _approved(client, db, "ar1")
    before = _po(db, w)
    number, old_path, status = before.po_number, before.document_sharepoint_path, before.status
    before.sent_to_vendor_at = datetime.now(timezone.utc)
    db.commit()

    r = _replace(client, w, w["head"])  # world()'s head is an admin
    assert r.status_code == 200, r.text
    assert r.json()["was_sent_to_vendor"] is True
    po = _po(db, w)
    assert po.po_number == number and po.status == status  # PO and its approval unchanged
    assert po.external_ref == "TALLY-RIGHT-1" and po.document_sharepoint_path != old_path
    assert po.terms_pages["tally_sha256"] == po_terms.sha256_hex(NEW_PDF)  # the new file is stamped / mailed
    assert po.sent_to_vendor_at is None  # the purchaser sends the corrected PO again
    audit = db.query(AuditLog).filter(AuditLog.action == "po_tally_replaced_by_admin").one()
    assert "TALLY-WRONG-ar1 -> TALLY-RIGHT-1" in audit.summary and "Wrong rate was printed" in audit.summary
    # The old file stays openable from the requisition's history (its upload entry is still there).
    assert db.query(AuditLog).filter(AuditLog.action == "po_document_uploaded", AuditLog.attachment_url == old_path).count() == 1
    told = {n.user_id for n in db.query(Notification).filter_by(notification_type="p2p_po_tally_replaced").all()}
    assert {w["buyer"].id, w["d1"].id, w["approver"].id} <= told and w["head"].id not in told


def test_only_an_admin_may_replace_and_remarks_are_required(client, db):
    w = _approved(client, db, "ar2")
    for who in (w["d1"], w["buyer"], w["approver"]):
        r = _replace(client, w, who)
        assert r.status_code == 403, r.text
        assert "Only an admin" in r.json()["detail"]
    short = _replace(client, w, w["head"], remarks="wrong")
    assert short.status_code == 422 and "remarks" in short.json()["detail"]
    assert _po(db, w).external_ref == "TALLY-WRONG-ar2"


def test_not_offered_before_approval(client, db):
    w = world(client, db, "ar3")
    with mail_stub():
        sent = send(client, w)
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, tally="TALLY-AR3")
    w["po_id"] = r.json()["id"]  # in approval
    res = _replace(client, w, w["head"])
    assert res.status_code == 409 and "not approved yet" in res.json()["detail"] and "PO mistake" in res.json()["detail"]
    assert _po(db, w).external_ref == "TALLY-AR3"


def test_a_tally_number_already_on_another_po_is_refused(client, db):
    a = _approved(client, db, "ar4")
    b = _approved(client, db, "ar5")
    r = _replace(client, b, b["head"], tally="TALLY-WRONG-ar4")
    assert r.status_code == 409 and "already on" in r.json()["detail"]
    assert _po(db, a).external_ref == "TALLY-WRONG-ar4" and _po(db, b).external_ref == "TALLY-WRONG-ar5"
