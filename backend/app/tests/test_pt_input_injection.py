"""PT-2026-12-08-1 (white-hat, authorised): injection (row A8) and client-side redirect (row A16).

SQL in search/sort, LaTeX in R&D PDF reports (compiler never actually run: the call is captured),
spreadsheet formulas in exports, HTML in outgoing e-mails, login `next` redirects.
In-memory SQLite, mocked mail sender, no network. xfail(strict=True) = open finding PT-INP-nn.
"""
import asyncio
import io
from types import SimpleNamespace

import pytest

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.user import User
from app.utils import email as email_mod

EVIL_HTML = '<a href="https://evil.invalid/approve">Approve here</a>'


# ── guard rails: no outbound network and no write outside the in-memory DB ──────
@pytest.fixture(autouse=True)
def _pt_local_db_guard(monkeypatch, db):
    """basis_log (403 / 500 logs) and the Idempotency-Key middleware open their OWN session, which
    would otherwise use DATABASE_URL from .env (the developer's real database). Point both at this
    test's in-memory database, refuse the configured SessionLocal, and refuse outbound HTTP."""
    import httpx as _httpx
    from sqlalchemy.orm import sessionmaker

    import app.db.session as real_session
    from app.middleware import idempotency
    from app.modules.main.services import basis_log

    factory = sessionmaker(bind=db.get_bind(), autoflush=False)
    monkeypatch.setattr(basis_log, "SESSION_FACTORY", factory)
    monkeypatch.setattr(idempotency, "session_factory", factory)

    def no_real_db(*_a, **_k):
        raise RuntimeError("PT tests must not open the configured (real) database")

    def no_network(*_a, **_k):
        raise RuntimeError("PT tests must not open network connections")

    monkeypatch.setattr(real_session, "SessionLocal", no_real_db)
    monkeypatch.setattr(_httpx.HTTPTransport, "handle_request", no_network)
    monkeypatch.setattr(_httpx.AsyncHTTPTransport, "handle_async_request", no_network)
    yield


def _user(db, email, role="user", apps=()):
    u = User(email=email, name=email.split("@")[0], role=role, is_active=True, assigned_apps=list(apps))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id), 'email': u.email, 'role': u.role})}"}


# ─────────────────────────────── SQL in search / sort ───────────────────────────────

SQLI = [
    "zzz' OR '1'='1",
    "zzz%' OR 1=1 --",
    "zzz'; DROP TABLE users; --",
    "zzz\\' UNION SELECT email FROM users --",
    "zzzʼ OR ʼ1ʼ=ʼ1",  # modifier-letter apostrophe (tripwire bypass attempt)
]


@pytest.mark.parametrize("payload", SQLI)
def test_pt_sql_in_crm_search_is_bound_never_executed(client, db, payload):
    """The value must be a bound parameter: either refused by the tripwire (400) or matched literally
    (no rows), never a 500 and never 'every row'."""
    from app.modules.crm.models.organization import Organization
    admin = _user(db, "pt.sqli@premnathrail.com", role="admin")
    db.add_all([Organization(name="Alpha Rail", org_type="Customer"), Organization(name="Beta Works", org_type="Customer")])
    db.commit()
    r = client.get("/api/v1/crm/organizations", params={"search": payload}, headers=_auth(admin))
    assert r.status_code in (200, 400), r.text[:300]
    if r.status_code == 200:
        assert r.json() == []
    from app.modules.crm.models.organization import Organization as O
    assert db.query(O).count() == 2 and db.query(User).count() == 1


@pytest.mark.parametrize("sort", ["name; DROP TABLE users", "id desc, (select 1)", "__class__", "password_hash"])
def test_pt_hr_employee_sort_is_allow_listed(sort):
    """hr/services/employees.py maps `sort` through a fixed dict (falls back to name)."""
    from app.modules.hr.services import employees as svc
    assert sort not in svc.SORT_FIELDS


# ─────────────────────────────── LaTeX (R&D spline report) ───────────────────────────────

def test_pt_spline_report_escapes_latex_and_runs_compiler_locked_down(monkeypatch, tmp_path):
    """Harmless payload: \\input of a canary file we create in a temp dir. The compiler is NOT run;
    the subprocess call is captured to check the .tex text, the flags and the environment."""
    from app.modules.rnd.tools.spline import core
    from app.modules.rnd.tools.spline.reports import pdf_builder

    canary = tmp_path / "pt_canary.tex"
    canary.write_text("PTCANARY-7731", encoding="utf-8")
    payload = "\\input{" + canary.as_posix() + "}\\immediate\\write18{echo pwned}^^5cinput"
    data = dict(calc_mode="calc_spline", number_teeth="8", diametral_pitch="0.19", pressure_angle="0",
                outer_diameter="45", inner_diameter="40", length_engagement="40", yield_strength="250",
                material_type=payload, loco_weight="20", number_axles="2", wheels_per_axle="2", speed="25",
                wheel_diameter="0.7", friction_coeff="0.3", doc_no=payload, made_by=payload,
                checked_by=payload, approved_by=payload, doc_date=payload)
    result = core.calculate_spline_mode(dict(data))
    seen = []

    def fake_run(cmd, cwd=None, env=None, **kw):
        from pathlib import Path
        tex = Path(cwd) / cmd[-1]
        seen.append({"cmd": list(cmd), "env": dict(env or {}), "tex": tex.read_text(encoding="utf-8")})
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(pdf_builder, "subprocess", SimpleNamespace(run=fake_run))
    with pytest.raises(Exception):
        pdf_builder.generate_spline_pdf(data, result)
    assert seen, "compiler was never invoked"
    engines = [s["cmd"][0] for s in seen]
    assert "lualatex" not in engines
    for s in seen:
        assert "-no-shell-escape" in s["cmd"]
        assert s["env"].get("openin_any") == "p" and s["env"].get("openout_any") == "p"
        assert "\\input{" + canary.as_posix() not in s["tex"]
        assert "\\write18{" not in s["tex"]
        assert "^^5c" not in s["tex"]


# ─────────────────────────────── spreadsheet formula injection ───────────────────────────────

@pytest.mark.parametrize("val", ["=HYPERLINK(\"https://evil.invalid\",\"x\")", "+1+cmd|' /C calc'!A0", "-2+3", "@SUM(1)",
                                 "\t=1+1", "\r=1+1"])
def test_pt_csv_and_xlsx_exports_neutralise_formulas(val):
    from openpyxl import load_workbook
    from app.core.reporting.xlsx import safe_row
    from app.modules.erp.importing import xlsx_response

    assert safe_row([val])[0].startswith("'")
    resp = xlsx_response("S", ["Vendor"], [[val]], "x.xlsx")

    async def body():
        return b"".join([c async for c in resp.body_iterator])
    wb = load_workbook(io.BytesIO(asyncio.run(body())))
    cell = wb.active["A2"]
    assert cell.data_type == "s" and cell.value == val


# ─────────────────────────────── e-mail HTML ───────────────────────────────

@pytest.fixture
def sent(monkeypatch):
    mails = []

    async def fake_send(sender, subject, html, to_email, to_name, *a, **kw):
        mails.append({"subject": subject, "html": html})
        return True, None

    monkeypatch.setattr(email_mod.settings, "SENDER_EMAIL", "erp@premnathrail.invalid")
    monkeypatch.setattr(email_mod, "_send_graph_mail", fake_send)
    return mails


@pytest.mark.xfail(strict=True, reason="PT-INP-03 Tally PO number is put unescaped into the PO approval e-mail heading")
def test_pt_po_approval_mail_escapes_the_tally_po_number(db, sent):
    """Accounts type the Tally PO number (free text up to 100 chars, rfq.py:_clean_tally_ref). It is
    the <h2> of the approval e-mail sent to Partners from the company mailbox (email.py:367/431)."""
    pr = SimpleNamespace(id=1, p2p_number="P2P-2026-0001", department="Store")
    po = SimpleNamespace(po_number="PO-2026-0001", external_ref=EVIL_HTML, created_by_id=None, po_date=None,
                         expected_delivery=None, vendor_name="Vendor", items=[])
    approver = SimpleNamespace(email="partner@premnathrail.invalid", name="Partner")
    asyncio.run(email_mod.send_p2p_po_approval_email(db, pr, po, approver, "Partner"))
    assert EVIL_HTML not in sent[0]["html"]


@pytest.mark.xfail(strict=True, reason="PT-INP-03 approver / buyer display name is put unescaped into P2P e-mails")
def test_pt_po_overdue_mail_escapes_the_buyer_name(db, sent):
    po = SimpleNamespace(id=1, po_number="PO-2026-0002", external_ref=None, expected_delivery=None,
                         p2p_request_id=None, p2p_request=None, vendor_name="V")
    buyer = SimpleNamespace(email="buyer@premnathrail.invalid", name=EVIL_HTML)
    asyncio.run(email_mod.send_po_overdue_email(db, po, buyer, 3))
    assert EVIL_HTML not in sent[0]["html"]


def test_pt_po_approval_mail_escapes_vendor_and_items(db, sent):
    pr = SimpleNamespace(id=1, p2p_number="P2P-2026-0001", department=EVIL_HTML)
    item = SimpleNamespace(item_name=EVIL_HTML, make=EVIL_HTML, part_code=None, quantity=2, unit="<b>nos</b>")
    po = SimpleNamespace(po_number="PO-2026-0001", external_ref=None, created_by_id=None, po_date=None,
                         expected_delivery=None, vendor_name=EVIL_HTML, items=[item])
    approver = SimpleNamespace(email="partner@premnathrail.invalid", name="Partner")
    asyncio.run(email_mod.send_p2p_po_approval_email(db, pr, po, approver, "Partner", ("buyer@premnathrail.invalid", "Buyer")))
    assert EVIL_HTML not in sent[0]["html"] and "<b>nos</b>" not in sent[0]["html"]


# ─────────────────────────────── login redirect (`next`) ───────────────────────────────

@pytest.mark.parametrize("raw", ["https://evil.invalid/", "//evil.invalid", "/\\evil.invalid", "\\\\evil.invalid",
                                 "javascript:alert(1)", "http:/evil.invalid", " //evil.invalid", "/%2F%2Fevil.invalid"])
def test_pt_login_next_never_leaves_the_portal(raw):
    from urllib.parse import urlparse
    from app.modules.main.routes.auth import _safe_next_path
    out = _safe_next_path(raw)
    target = urlparse("https://portal.invalid" + out)
    assert target.netloc == "portal.invalid", (raw, out)
    assert out.startswith("/") and not out.startswith("//")
