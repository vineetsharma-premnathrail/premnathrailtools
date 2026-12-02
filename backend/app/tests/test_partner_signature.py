"""Partner signatures (owner, 2026-12-01): Organization > Info > Partners holds each Partner's signature;
the approving Partner's signature is stamped on the Tally PO once the PO is finally approved. Since 2026-12-02 it is drawn together
with the company stamp as one block on EVERY page (Tally PO and terms pages) - see test_p2p_po_buyer_terms.py."""
import io
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas

from app.modules.main.models.user import User
from app.modules.organization.models.approval import ApprovalRequest, ApprovalRequestStep
from app.modules.organization.models.partner_signature import PartnerSignature
from app.modules.p2p import po_signature
from app.modules.p2p.approvals import PO_ENTITY
from app.tests.test_cov_org_company import API, audit_rows, auth, make_user, setup_company
from app.utils.pdf_signature import clean_signature, stamp_pdf


def _sig_png(fmt="PNG") -> bytes:
    """White paper, a dark stroke in the middle."""
    img = Image.new("RGB", (400, 200), "white")
    for x in range(100, 300):
        for y in range(95, 105):
            img.putpixel((x, y), (20, 20, 60))
    out = io.BytesIO()
    img.save(out, format=fmt)
    return out.getvalue()


def _pdf(pages=2) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i in range(pages):
        c.drawString(72, 720, f"Tally PO page {i + 1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def _has_image(page) -> bool:
    xo = (page.get("/Resources") or {}).get("/XObject") or {}
    return any(xo[k].get_object().get("/Subtype") == "/Image" for k in xo)


# --- Image cleaning / stamping ---------------------------------------------

def test_clean_signature_makes_paper_transparent_and_trims():
    png, w, h = clean_signature(_sig_png("JPEG"), "sig.jpg")
    img = Image.open(io.BytesIO(png))
    assert img.format == "PNG" and img.mode == "RGBA"
    assert (w, h) == img.size and w <= 210 and h <= 20  # trimmed to the stroke
    assert img.getpixel((w // 2, h // 2))[3] == 255  # ink kept


@pytest.mark.parametrize("raw,why", [
    (b"", "empty"),
    (b"not an image at all", "could not be read"),
])
def test_clean_signature_rejects_bad_files(raw, why):
    with pytest.raises(HTTPException) as e:
        clean_signature(raw, "x.png")
    assert e.value.status_code == 422 and why in e.value.detail


def test_clean_signature_rejects_blank_and_gif():
    blank = io.BytesIO()
    Image.new("RGB", (50, 50), "white").save(blank, format="PNG")
    with pytest.raises(HTTPException, match="No signature was found"):
        clean_signature(blank.getvalue())
    gif = io.BytesIO()
    Image.new("RGB", (50, 50), "black").save(gif, format="GIF")
    with pytest.raises(HTTPException, match="PNG or JPG"):
        clean_signature(gif.getvalue())


def test_stamp_pdf_only_on_chosen_pages():
    png, _w, _h = clean_signature(_sig_png())
    last = PdfReader(io.BytesIO(stamp_pdf(_pdf(3), png, pages="last", caption="Approved by X, 01/12/2026")))
    assert [_has_image(p) for p in last.pages] == [False, False, True]
    assert "Approved by X" in last.pages[2].extract_text()
    first = PdfReader(io.BytesIO(stamp_pdf(_pdf(3), png, pages="first")))
    assert [_has_image(p) for p in first.pages] == [True, False, False]
    every = PdfReader(io.BytesIO(stamp_pdf(_pdf(2), png, pages="all")))
    assert all(_has_image(p) for p in every.pages)


# --- Organization > Info > Partners > Signature ----------------------------

def _upload(client, h, uid, raw=None, name="sig.png"):
    return client.put(f"{API}/partners/{uid}/signature", files={"file": (name, raw or _sig_png(), "image/png")}, headers=h)


def test_partner_signature_upload_view_delete_and_audit(client, db):
    admin = make_user(db, "sg_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    p = make_user(db, "sg_partner@premnathrail.com")
    other = make_user(db, "sg_other@premnathrail.com")
    h = auth(admin)
    client.put(f"{API}/partners", json={"user_ids": [p.id]}, headers=h)

    r = _upload(client, h, p.id)
    assert r.status_code == 200, r.text
    assert r.json()[0]["has_signature"] is True and r.json()[0]["signature_uploaded_at"]
    got = client.get(f"{API}/partners/{p.id}/signature", headers=h)
    assert got.status_code == 200 and got.headers["content-type"] == "image/png" and got.content.startswith(b"\x89PNG")
    assert _upload(client, h, p.id).status_code == 200  # replace
    assert [a.action for a in audit_rows(db, "company") if a.action.startswith("partner_signature")] == [
        "partner_signature_added", "partner_signature_replaced"]

    assert _upload(client, h, other.id).status_code == 404  # not a Partner
    assert _upload(client, h, p.id, raw=b"junk").status_code == 422

    r = client.delete(f"{API}/partners/{p.id}/signature", headers=h)
    assert r.status_code == 200 and r.json()[0]["has_signature"] is False
    assert client.get(f"{API}/partners/{p.id}/signature", headers=h).status_code == 404


def test_partner_signature_needs_partners_edit(client, db):
    admin = make_user(db, "sg2_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    p = make_user(db, "sg2_partner@premnathrail.com")
    plain = make_user(db, "sg2_plain@premnathrail.com")
    client.put(f"{API}/partners", json={"user_ids": [p.id]}, headers=auth(admin))
    _upload(client, auth(admin), p.id)
    assert _upload(client, auth(plain), p.id).status_code == 403
    assert client.get(f"{API}/partners/{p.id}/signature", headers=auth(plain)).status_code == 403
    assert client.delete(f"{API}/partners/{p.id}/signature", headers=auth(plain)).status_code == 403


def test_removing_a_partner_drops_their_signature(client, db):
    admin = make_user(db, "sg3_admin@premnathrail.com", role="admin")
    setup_company(client, admin)
    p = make_user(db, "sg3_partner@premnathrail.com")
    client.put(f"{API}/partners", json={"user_ids": [p.id]}, headers=auth(admin))
    _upload(client, auth(admin), p.id)
    client.put(f"{API}/partners", json={"user_ids": []}, headers=auth(admin))
    assert db.query(PartnerSignature).filter(PartnerSignature.user_id == p.id).count() == 0


# --- Procurement: stamped on the approved Tally PO --------------------------

def _po_request(db, po_id, status, decider, step_status="approved"):
    now = datetime.now(timezone.utc)
    req = ApprovalRequest(workflow_key="p2p.purchase_order", module_key="p2p", entity_type=PO_ENTITY, entity_id=po_id,
                          title="PO", status=status, submitted_at=now)
    db.add(req)
    db.flush()
    db.add(ApprovalRequestStep(request_id=req.id, sequence=1, stage_name="Partner", approver_id=decider.id,
                               status=step_status, decided_by_id=decider.id, decided_at=now))
    db.commit()


def _signed_partner(db, email):
    u = User(email=email, name="Madhav Arora", role="user", is_active=True, is_partner=True, assigned_apps=["p2p"])
    db.add(u)
    db.commit()
    png, w, h = clean_signature(_sig_png())
    db.add(PartnerSignature(user_id=u.id, image_png=png, width_px=w, height_px=h, uploaded_at=datetime.now(timezone.utc)))
    db.commit()
    return u


def test_po_signed_only_after_final_partner_approval(db):
    partner = _signed_partner(db, "sg4_partner@premnathrail.com")
    pdf = _pdf(2)
    po = SimpleNamespace(id=987654, po_number="PO/T/1")

    assert po_signature.sign(db, po, pdf) == pdf  # no approval yet
    _po_request(db, po.id, "pending", partner)
    assert po_signature.sign(db, po, pdf) == pdf  # not final

    _po_request(db, po.id, "approved", partner)
    signed = PdfReader(io.BytesIO(po_signature.sign(db, po, pdf)))
    assert [_has_image(p) for p in signed.pages] == [True, True]  # every page (2026-12-02), the stamp is missing: the signature alone
    assert "Approved by Madhav Arora" in signed.pages[0].extract_text()
    # With no company stamp saved the status says so (the signature is still printed).
    assert po_signature.signature_status(db, po)["signed_by"] == "Madhav Arora" and "company stamp" in po_signature.signature_status(db, po)["note"]

    assert po_signature.sign(db, po, b"not a pdf") == b"not a pdf"


def test_po_unsigned_when_approver_is_not_partner_or_has_no_signature(db):
    plain = User(email="sg5_plain@premnathrail.com", name="Buyer Head", role="user", is_active=True, assigned_apps=["p2p"])
    nosig = User(email="sg5_nosig@premnathrail.com", name="Tusshar Arora", role="user", is_active=True, is_partner=True, assigned_apps=["p2p"])
    db.add_all([plain, nosig])
    db.commit()
    pdf = _pdf(1)
    po1, po2 = SimpleNamespace(id=987655, po_number="PO/T/2"), SimpleNamespace(id=987656, po_number="PO/T/3")
    _po_request(db, po1.id, "approved", plain)
    _po_request(db, po2.id, "approved", nosig)
    assert po_signature.sign(db, po1, pdf) == pdf
    assert po_signature.sign(db, po2, pdf) == pdf
    assert "no signature saved" in po_signature.signature_status(db, po2)["note"]
