"""QA pack for the PO flow of 2026-12-02 (buyer terms step -> approval -> return reasons -> Director stamp), added on top of
test_p2p_po_buyer_terms.py. Only what that file does not already prove:

 * the upload really queues NO approval mail and NO approval request, and the PO is visible in the right stages (RFQ stage, desk queue, tracker)
 * another buyer / an approver / the requester cannot submit or change the terms (not only open them)
 * Send to vendor in EVERY stage of the real flow (waiting, in approval, returned for re-upload, re-uploaded, approved)
 * four-eyes: the uploader(s), the buyer who submits, and the head who submits instead of the buyer
 * return by a non-approver, audit text of the return reason, Accounts re-upload rules
 * the migration back-fill (the very SQL of the migration file, run on the test DB)
 * the terms pages' "Page 2 of N" counts the real pages of the uploaded Tally PO
"""
import io
import re
from pathlib import Path
from unittest import mock

from reportlab.pdfgen import canvas

from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.notification import Notification
from app.modules.organization.models.approval import ApprovalRequest
from app.modules.organization.services import approval_engine as engine
from app.modules.p2p import po_terms
from app.modules.p2p.approvals import PO_ENTITY
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.models.rfq import RFQ
from app.modules.p2p.models.rfq_handoff import RFQVendorHandoff
from app.modules.p2p.po_tracking import STAGES
from app.modules.p2p.routes import rfq as rfq_routes
from app.tests.p2p_desk_helpers import DESK, RFQS, TERMS, approve_po, desk_upload, desk_user, h, mail_stub, plain_user, send, submit_terms, world
from app.tests.p2p_po_helpers import PDF, sharepoint_stub
from app.tests.p2p_workflow_helpers import set_po_workflow
from app.tests.test_p2p_po_buyer_terms import _bells, _in_approval, _po, _po_for_docx, _all_terms, _docx_text, _req, _return, _terms, _waiting
from app.tests.test_p2p_requests import _purchaser, _sqlite_number_series  # noqa: F401 - autouse fixture

VENDOR_BODY = {"to": ["v@vendor.test"], "subject": "Our PO", "body": "Please find the PO attached."}


def _step_users(db, w):
    return {s.approver_id for s in _req(db, w).steps}


# ── 1. the upload ────────────────────────────────────────────────────────────

def test_the_desk_upload_queues_no_approval_mail_and_lands_in_the_waiting_stage_everywhere(client, db):
    queued = []
    with mock.patch.object(rfq_routes, "_queue_po_emails", lambda *a, **k: queued.append(a)):
        w = _waiting(client, db, "q1")
        assert queued == []  # no approver mail at upload
        po = _po(db, w)
        assert po.status == "draft" and po.waiting_on == "buyer_terms" and po.store_release_required is True
        assert engine.latest_request(db, PO_ENTITY, w["po_id"]) is None
        assert db.query(ApprovalRequest).filter_by(entity_id=w["po_id"], entity_type=PO_ENTITY).count() == 0
        # RFQ stage, desk queue and the tracker all say "waiting for the buyer"
        assert db.get(RFQ, w["rfq_id"]).stage == "po_uploaded"
        q = client.get(f"{DESK}/queue", headers=h(w["d2"])).json()
        assert q["rows"][0]["state"] == "buyer_terms" and q["counts"].get("buyer_terms") == 1
        assert _terms(client, w).json()["stage_label"] == STAGES["buyer_terms"] == "Waiting for purchaser's terms"
        # the approvers got no bell either: nothing to decide yet
        assert db.query(Notification).filter(Notification.user_id == w["approver"].id).count() == 0
        # the buyer's Save is what sends the approval mail, exactly once
        assert submit_terms(client, w, w["po_id"]).status_code == 200
        assert len(queued) == 1


def test_the_buyer_is_told_exactly_once_per_upload_and_the_uploaders_colleague_is_not(client, db):
    w = _waiting(client, db, "q2")
    assert len(_bells(db, w["buyer"], "p2p_po_desk_uploaded")) == 1
    for u in (w["d1"], w["d2"], w["approver"], w["requester"]):
        assert _bells(db, u, "p2p_po_desk_uploaded") == [], u.email
    note = _bells(db, w["buyer"], "p2p_po_desk_uploaded")[0]
    assert w["buyer"].id == note.user_id and "terms" in note.title.lower()


# ── 2. who may submit / change the terms ─────────────────────────────────────

def test_another_buyer_an_approver_and_the_requester_cannot_submit_or_change_the_terms(client, db):
    w = _waiting(client, db, "o1")
    other_buyer = _purchaser(db, "o1.otherbuyer@premnathrail.com")  # a buyer of some other RFQ
    for who in (other_buyer, w["approver"], w["requester"]):
        s = submit_terms(client, w, w["po_id"], who=who)
        assert s.status_code == 403, (who.email, s.text)
        assert s.json()["detail"]  # a real reason, not an empty body
        p = client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Hacked"}}, headers=h(who))
        assert p.status_code == 403, (who.email, p.text)
    po = _po(db, w)
    assert po.waiting_on == "buyer_terms" and po.status == "draft" and not (po.terms_pages or {}).get("fields")  # nothing frozen (only the Tally fingerprint)
    assert engine.latest_request(db, PO_ENTITY, w["po_id"]) is None


def test_the_purchase_head_submit_is_recorded_under_the_head_and_the_buyer_is_also_barred_from_approving(client, db):
    """Spec: 'If the buyer is away, the Purchase head may do this step.' Fix wave 2026-12-02 (L3): the PO's buyer is barred from approving
    too, whoever submitted it - the submitter (the head) is barred as the requester, the buyer as the PO's buyer."""
    w = _waiting(client, db, "hs")
    set_po_workflow(db, [w["approver"].id, w["buyer"].id], w["head"])
    r = submit_terms(client, w, w["po_id"], who=w["head"])
    assert r.status_code == 200, r.text
    assert r.json()["terms_submitted_by_name"] == w["head"].name
    req = _req(db, w)
    assert req.requester_id == w["head"].id
    assert _step_users(db, w) == {w["approver"].id}


def test_a_failed_submit_changes_nothing(client, db):
    w = _waiting(client, db, "fs")
    before = _po(db, w).terms_pages
    r = submit_terms(client, w, w["po_id"], who=w["d1"])
    assert r.status_code == 403
    po = _po(db, w)
    assert po.terms_pages == before and po.terms_submitted_at is None and po.terms_submitted_by_id is None and po.waiting_on == "buyer_terms"


def test_the_terms_cannot_be_changed_after_a_final_approval_even_by_the_head_or_admin(client, db):
    w = _in_approval(client, db, "la")
    approve_po(client, w, w["po_id"])
    for who in (w["buyer"], w["head"]):
        r = client.put(f"{TERMS}/{w['po_id']}/terms", json={"sections": {"acceptance": "New text"}}, headers=h(who))
        assert r.status_code == 409 and "locked" in r.json()["detail"], r.text
        assert submit_terms(client, w, w["po_id"], who=who).status_code == 409
    assert _terms(client, w, who=w["head"]).json()["can_submit"] is False


# ── 4. return reasons: edge cases ────────────────────────────────────────────

def test_only_an_approver_of_the_po_can_return_it_and_nothing_changes_when_refused(client, db):
    w = _in_approval(client, db, "ra")
    for who in (w["buyer"], w["d1"], w["requester"]):
        r = _return(client, db, w, reason="po_mistake", who=who)
        assert r.status_code == 403, (who.email, r.text)
    assert _po(db, w).status == "issued" and _po(db, w).waiting_on is None and _req(db, w).status == "pending"


def test_the_return_reason_is_stored_on_the_request_and_named_in_the_history(client, db):
    w = _in_approval(client, db, "rh")
    r = _return(client, db, w, reason="pr_mistake", comment="Project head missing")
    assert r.status_code == 200, r.text
    assert _req(db, w).return_reason == "pr_mistake"
    row = db.query(AuditLog).filter(AuditLog.action == "approval_returned").order_by(AuditLog.id.desc()).first()
    assert row is not None
    blob = " ".join(str(v) for v in row.__dict__.values() if isinstance(v, str))
    assert "[PR mistake" in blob and "Project head missing" in blob, blob


def test_a_po_mistake_return_is_reuploaded_by_accounts_and_a_user_without_create_on_purchase_orders_cannot(client, db):
    """By design (owner, 2026-12-01: 'the tick decides') a buyer who also holds Create on Purchase Orders may replace the file too;
    a user without that tick may not."""
    w = _in_approval(client, db, "ru")
    assert _return(client, db, w, reason="po_mistake").status_code == 200
    with sharepoint_stub():
        nobody = plain_user(db, "ru.nocreate@premnathrail.com", ["p2p:purchase_orders:view", "p2p:purchase_orders:edit"])
        no = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-RU-BUYER"},
                         files={"file": ("x.pdf", PDF, "application/pdf")}, headers=h(nobody))
        assert no.status_code == 403 and no.json()["detail"], no.text
        assert _po(db, w).waiting_on == "accounts_reupload"
        ok = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-RU-D2"},
                         files={"file": ("y.pdf", PDF, "application/pdf")}, headers=h(w["d2"]))
        assert ok.status_code == 200, ok.text
    assert _po(db, w).waiting_on == "buyer_terms" and _po(db, w).external_ref == "TALLY-RU-D2"


def test_after_a_reupload_by_a_second_accounts_user_both_uploaders_stay_out_of_the_new_approval(client, db):
    w = world(client, db, "ru2")
    set_po_workflow(db, [w["approver"].id, w["d1"].id, w["d2"].id], w["head"])
    with mail_stub():
        sent = send(client, w)
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, terms=False)
    assert r.status_code == 200, r.text
    w["po_id"] = r.json()["id"]
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    assert _return(client, db, w, reason="po_mistake").status_code == 200
    with sharepoint_stub():
        up = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-RU2-NEW"},
                         files={"file": ("n.pdf", PDF, "application/pdf")}, headers=h(w["d2"]))
    assert up.status_code == 200, up.text
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    assert _step_users(db, w) == {w["approver"].id}  # neither d1 (first uploader) nor d2 (re-uploader) can approve


def test_a_pr_mistake_return_keeps_the_terms_the_buyer_saved_and_a_second_return_works_again(client, db):
    w = _in_approval(client, db, "p2")
    assert _terms(client, w).json()["fields"]
    assert _return(client, db, w, reason="pr_mistake").status_code == 200
    assert client.put(f"{TERMS}/{w['po_id']}/terms", json={"fields": {"freight": "Vendor pays"}}, headers=h(w["buyer"])).status_code == 200
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    # return again, this time for a PO mistake: still works on the second approval round
    assert _return(client, db, w, reason="po_mistake").status_code == 200
    assert _po(db, w).waiting_on == "accounts_reupload"
    reqs = db.query(ApprovalRequest).filter_by(entity_type=PO_ENTITY, entity_id=w["po_id"]).order_by(ApprovalRequest.id).all()
    assert [r.status for r in reqs] == ["returned", "returned"] and [r.return_reason for r in reqs] == ["pr_mistake", "po_mistake"]


# ── 6. Send to vendor in every stage ─────────────────────────────────────────

def _vendor_mail(client, w, who=None):
    return client.post(f"{TERMS}/{w['po_id']}/vendor-mail", json=VENDOR_BODY, headers=h(who or w["buyer"]))


def test_send_to_vendor_is_refused_in_every_real_stage_before_approval_and_allowed_after(client, db, monkeypatch):
    sent = []

    async def fake_pdf(_db, _po, _user, strict=False):
        return b"%PDF-1.4 merged"

    async def fake_send(sender, to, cc, subject, body, filename, pdf, extra_files=None):
        sent.append(to)

    monkeypatch.setattr(po_terms, "merged_pdf", fake_pdf)
    monkeypatch.setattr(po_terms, "send_mail", fake_send)

    w = _waiting(client, db, "sv2")
    r = _vendor_mail(client, w)  # waiting for the buyer's terms
    assert r.status_code == 409 and "after its final approval" in r.json()["detail"] and "waiting for purchaser" in r.json()["detail"].lower(), r.text
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    r = _vendor_mail(client, w)  # in approval
    assert r.status_code == 409 and "in approval" in r.json()["detail"].lower(), r.text
    assert _vendor_mail(client, w, who=w["d1"]).status_code == 409  # Accounts too
    assert _return(client, db, w, reason="po_mistake").status_code == 200
    r = _vendor_mail(client, w)  # returned, Accounts to re-upload
    assert r.status_code == 409 and "returned" in r.json()["detail"].lower(), r.text
    with sharepoint_stub():
        up = client.post(f"{RFQS}/{w['rfq_id']}/po-draft/{w['po_id']}/document", data={"tally_po_no": "TALLY-SV2-FIX"},
                         files={"file": ("f.pdf", PDF, "application/pdf")}, headers=h(w["d1"]))
    assert up.status_code == 200, up.text
    assert _vendor_mail(client, w).status_code == 409  # back to the buyer for terms
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    assert _vendor_mail(client, w).status_code == 409  # in approval again
    assert sent == []  # nothing left the building

    approve_po(client, w, w["po_id"])
    ok = _vendor_mail(client, w)
    assert ok.status_code == 200, ok.text
    assert sent == [["v@vendor.test"]]
    assert _po(db, w).sent_to_vendor_at is not None


def test_a_rejected_po_is_never_sent_to_the_vendor(client, db):
    w = _in_approval(client, db, "rj")
    r = client.post(f"/api/v1/approvals/requests/{_req(db, w).id}/decide", json={"decision": "reject", "comment": "Not needed"}, headers=h(w["approver"]))
    assert r.status_code == 200, r.text
    assert _vendor_mail(client, w).status_code == 409


# ── 7. four-eyes ─────────────────────────────────────────────────────────────

def test_the_buyer_who_submits_cannot_approve_his_own_po(client, db):
    w = _waiting(client, db, "fe")
    set_po_workflow(db, [w["approver"].id, w["buyer"].id], w["head"])
    assert submit_terms(client, w, w["po_id"]).status_code == 200
    assert w["buyer"].id not in _step_users(db, w) and w["approver"].id in _step_users(db, w)
    r = client.post(f"/api/v1/p2p/requests/{w['pr_id']}/approve-po", json={"comment": "self", "po_id": w["po_id"]}, headers=h(w["buyer"]))
    assert r.status_code in (400, 403), r.text
    assert _po(db, w).status == "issued"
    direct = client.post(f"/api/v1/approvals/requests/{_req(db, w).id}/decide", json={"decision": "approve", "comment": "self"}, headers=h(w["buyer"]))
    assert direct.status_code in (400, 403) and ("own" in direct.text or "four-eyes" in direct.text or "not" in direct.text.lower()), direct.text


def test_when_the_only_approver_is_the_buyer_the_submit_is_refused_with_a_reason_and_the_po_keeps_waiting(client, db):
    w = _waiting(client, db, "fe2")
    set_po_workflow(db, [w["buyer"].id], w["head"])
    r = submit_terms(client, w, w["po_id"])
    assert r.status_code >= 400, r.text
    assert "four-eyes" in r.text or "approver" in r.text.lower(), r.text
    po = _po(db, w)
    assert po.status == "draft" and po.waiting_on == "buyer_terms" and po.terms_submitted_at is None  # nothing half-done
    assert engine.latest_request(db, PO_ENTITY, w["po_id"]) is None


def test_the_uploader_cannot_approve_even_when_he_is_the_only_named_approver(client, db):
    w = world(client, db, "fe3")
    set_po_workflow(db, [w["d1"].id], w["head"])
    with mail_stub():
        sent = send(client, w)
    r = desk_upload(client, db, sent.json()["handoffs"][0]["id"], w["d1"], w, terms=False)
    assert r.status_code == 200, r.text
    w["po_id"] = r.json()["id"]
    s = submit_terms(client, w, w["po_id"])
    assert s.status_code >= 400 and ("four-eyes" in s.text or "approver" in s.text.lower()), s.text
    assert _po(db, w).waiting_on == "buyer_terms"


# ── 8. the migration back-fill ───────────────────────────────────────────────

def _backfill_sql() -> str:
    src = next(Path(__file__).resolve().parents[2].glob("alembic/versions/b4d6f8a0c2e5_*.py")).read_text(encoding="utf-8")
    m = re.search(r'op\.execute\(\s*f"(UPDATE \{PO\} SET[^"]*)"\s*"([^"]*)"\s*\)', src)
    assert m, "the back-fill UPDATE is no longer in the migration"
    return (m.group(1) + m.group(2)).replace("{PO}", "p2p_purchase_orders")


def test_the_migration_backfill_parks_only_draft_store_release_pos_and_leaves_the_rest(db):
    from sqlalchemy import text
    from datetime import date

    def mk(no, status, release, waiting=None):
        po = P2PPurchaseOrder(po_number=no, status=status, po_date=date(2026, 12, 2), store_release_required=release, waiting_on=waiting)
        db.add(po)
        db.flush()
        return po.id

    ids = {
        "draft_release": mk("BF/1", "draft", True),
        "draft_plain": mk("BF/2", "draft", False),
        "issued_release": mk("BF/3", "issued", True),      # in approval
        "approved_release": mk("BF/4", "approved", True),
        "returned_set": mk("BF/5", "draft", True, "accounts_reupload"),  # a re-run never overwrites an existing state
        "cancelled_release": mk("BF/6", "cancelled", True),
    }
    db.commit()
    sql = _backfill_sql()
    assert "store_release_required" in sql and "status = 'draft'" in sql and "waiting_on IS NULL" in sql
    db.execute(text(sql))
    db.commit()
    got = {k: db.execute(text("SELECT waiting_on FROM p2p_purchase_orders WHERE id = :i"), {"i": i}).scalar() for k, i in ids.items()}
    assert got == {"draft_release": "buyer_terms", "draft_plain": None, "issued_release": None, "approved_release": None,
                   "returned_set": "accounts_reupload", "cancelled_release": None}
    # idempotent: a second run changes nothing
    db.execute(text(sql))
    db.commit()
    again = {k: db.execute(text("SELECT waiting_on FROM p2p_purchase_orders WHERE id = :i"), {"i": i}).scalar() for k, i in ids.items()}
    assert again == got


def test_the_migration_is_one_head_on_top_of_the_partner_signatures_revision():
    src = next(Path(__file__).resolve().parents[2].glob("alembic/versions/b4d6f8a0c2e5_*.py")).read_text(encoding="utf-8")
    assert 'down_revision = "a7c9e1b3d5f2"' in src and 'revision = "b4d6f8a0c2e5"' in src
    for stmt in ("add_column", "create_table", "create_index"):
        assert stmt in src
    guards = src.count("not in cols") + src.count("not in _cols") + src.count("not in tables") + src.count("not in _indexes")
    assert guards >= 5  # every addition is guarded: running it twice is safe


# ── 9. the terms pages ───────────────────────────────────────────────────────

def _pdf(pages):
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for _ in range(pages):
        c.showPage()
    c.save()
    return buf.getvalue()


def test_page_x_of_y_counts_the_real_pages_of_the_uploaded_tally_po(db, monkeypatch):
    import asyncio
    from app.core.config import settings
    from app.utils import sharepoint

    async def three(_site, _path):
        return _pdf(3), "application/pdf"

    async def junk(_site, _path):
        return b"not a pdf", "application/octet-stream"

    async def boom(_site, _path):
        raise RuntimeError("SharePoint down")

    po = _po_for_docx()
    po.document_sharepoint_path = "x/y.pdf"
    monkeypatch.setattr(settings, "SHAREPOINT_SITE_ID", "site")
    monkeypatch.setattr(sharepoint, "download_file_content", three)
    n = asyncio.run(po_terms._tally_pages(po))
    assert n == 3
    _doc, lines = _docx_text(po, _all_terms(), tally_pages=n)
    heads = [t for t in lines if t.startswith("PO No:")]
    assert heads[0].endswith("\tPage 4 of 5") and heads[1].endswith("\tPage 5 of 5")
    monkeypatch.setattr(sharepoint, "download_file_content", junk)
    assert asyncio.run(po_terms._tally_pages(po)) == 1
    monkeypatch.setattr(sharepoint, "download_file_content", boom)
    assert asyncio.run(po_terms._tally_pages(po)) == 1
    po.document_sharepoint_path = None
    assert asyncio.run(po_terms._tally_pages(po)) == 1


def test_the_terms_word_file_has_no_letterhead_a_test_certificates_block_and_general_terms_numbered_from_01():
    doc, lines = _docx_text(_po_for_docx(), _all_terms(), tally_pages=1)
    sec = doc.sections[0]
    assert not doc.inline_shapes and not any(p.text.strip() for p in sec.header.paragraphs) and not doc.tables
    assert "Page 2 of 3" in lines[0]
    assert any(t.startswith("Test Certificate/Material Test Certificate/Inspection reports") for t in lines)
    assert "General Terms-" in lines
    first = lines[lines.index("General Terms-") + 1:]
    first = [t for t in first if t.strip()]
    assert first[0].startswith("01.\t") and first[1].startswith("02.\t")
    sections = po_terms.PAGE3_SECTIONS
    assert [k for k, _h, _d in sections][0] == "test_certificates"


def test_the_terms_pages_prefill_gives_a_blank_payment_term_when_nobody_named_one(client, db):
    w = _waiting(client, db, "pf2")
    po = _po(db, w)
    from app.modules.p2p.models.vendor_quotation import VendorQuotation
    vq = db.get(VendorQuotation, po.vendor_quotation_id)
    vq.payment_terms = None
    db.get(RFQ, w["rfq_id"]).payment_terms = None
    db.commit()
    f = {x["key"]: x["value"] for x in _terms(client, w).json()["fields"]}
    assert f["payment_terms"] == ""
    assert f["delivery"].startswith("Within 7 days of the PO date")
