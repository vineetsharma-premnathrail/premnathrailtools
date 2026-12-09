"""Purchase tracking Excel (spec 2.8): one row per requisition line x live PO line, lines without a PO still
present, prices blank without the Prices switches, only the viewer's data scope, real 422 limits, a fixed number
of queries. Also: the existing M.I.S export blanks PO value without PO price access."""
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from itertools import count

import pytest
from openpyxl import load_workbook
from sqlalchemy import event

from app.modules.main.models.role import Role
from app.modules.main.models.user import User
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.p2p_request_item import P2PRequestItem
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.reports import purchase_tracking
from app.tests.p2p_workflow_helpers import master_item
from app.tests import test_p2p_multi_buyer_receiving as _mbr
from app.tests.test_p2p_multi_buyer_receiving import _po
from app.tests.test_p2p_requests import (  # noqa: F401 — _sqlite_number_series is an autouse fixture
    _approve_pr, _create_pr, _requester, _sqlite_number_series, auth_header,
)

URL = "/api/v1/p2p/mis/purchase-tracking/export"
MIS_EXPORT = "/api/v1/p2p/mis/export"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
VIEW = ["p2p:mis:view", "p2p:mis.purchase_tracking:export"]
# A feature grant "customises" its tab (permission_registry.expand_grants): the tab's other features, the Prices
# switch included, are then NOT inherited from the tab's View - so these hold the tab but not its prices.
PO_NO_PRICES = ["p2p:purchase_orders:view", "p2p:purchase_orders.history:view"]
RFQ_NO_PRICES = ["p2p:rfq:view", "p2p:rfq.comparison:view"]
PO_PRICES = ["p2p:purchase_orders.prices:view"]   # a feature grant implies the tab's View
RFQ_PRICES = ["p2p:rfq.prices:view"]
REQUESTER = ["p2p:purchase_requisitions:view", "p2p:purchase_requisitions:create"]
_seq = count(1)
split = _mbr.split  # fixture: one requisition, two POs, two buyers


def _role_user(db, grants, scope="organization"):
    n = next(_seq)
    role = Role(name=f"trk export {n}", permissions=list(grants), data_scopes={"p2p": scope})
    u = User(email=f"trk.export{n}@premnathrail.com", name=f"trk export {n}", role="user", is_active=True, assigned_apps=[])
    db.add_all([role, u])
    db.commit()
    u.roles = [role]
    db.commit()
    return u


def _admin(db):
    n = next(_seq)
    u = User(email=f"trk.admin{n}@premnathrail.com", name=f"trk admin {n}", role="admin", is_active=True, assigned_apps=[])
    db.add(u)
    db.commit()
    return u


def _sheet(response, name="Purchase tracking"):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith(XLSX)
    wb = load_workbook(BytesIO(response.content))
    ws = wb[name]
    headers = [c.value for c in ws[4]]
    rows = [dict(zip(headers, [c.value for c in r])) for r in ws.iter_rows(min_row=5) if any(c.value is not None for c in r)]
    return headers, rows


def _get(client, user, **params):
    return client.get(URL, params=params, headers=auth_header(user))


def _col(headers, prefix):
    return next(h for h in headers if h.startswith(prefix))


@pytest.fixture
def world(client, db, split):
    """The split requisition (line A on PO-1 released, line B on PO-2 in approval) + a second PO on line A,
    a second approved requisition with no PO at all, and a third still in approval."""
    s = split
    s["po3"] = _po(db, s["pr"], s["line_a"], 2, f"PO-SPL-3-{s['pr'].id}", buyer=s["b0"], rfq=s["rfq1"], approval="approved", price=90.0)
    s["po2"].vendor_id = 777
    db.commit()
    req = _requester(db, "trk.export.req@premnathrail.com")
    s["req"] = req
    other = _create_pr(client, req)
    _approve_pr(client, other)
    s["other_id"] = other["id"]
    s["other_no"] = other["p2p_number"]
    waiting = _create_pr(client, req)  # left in approval
    s["waiting_no"] = waiting["p2p_number"]
    s["pr_no"] = s["pr"].p2p_number
    return s


# ── content ─────────────────────────────────────────────────────────────────

def test_one_row_per_line_and_po_and_lines_without_po_are_present(client, db, world):
    s = world
    headers, rows = _sheet(_get(client, _admin(db)))
    mine = [r for r in rows if r["PR no."] == s["pr_no"]]
    # Line A on two POs -> two rows; line B on one PO -> one row.
    assert sorted((r["Line #"], r["PO no."]) for r in mine) == sorted([
        (1, s["po1"].po_number), (1, s["po3"].po_number), (2, s["po2"].po_number)])
    # The requisition with no PO: its lines are rows with the PO columns empty.
    bare = [r for r in rows if r["PR no."] == s["other_no"]]
    assert bare and all(not r["PO no."] and r["GRN"] == "No" for r in bare)
    # The one still in approval says so on every line.
    waiting = [r for r in rows if r["PR no."] == s["waiting_no"]]
    assert waiting and all(r["Line status"] == "Requisition in approval" for r in waiting)
    assert "Premnathrail" not in "".join(headers)  # headings carry no brand / system words


def test_po_columns_state_and_stage(client, db, world):
    s = world
    _, rows = _sheet(_get(client, _admin(db)))
    by_po = {r["PO no."]: r for r in rows if r["PO no."]}
    one, two = by_po[s["po1"].po_number], by_po[s["po2"].po_number]
    assert one["PO approval status"].startswith("Approved") and one["Current stage"] == "With vendor"
    assert two["PO approval status"].startswith("In approval") and two["Current stage"] == "In approval"
    assert one["PO qty"] == 10 and one["Balance"] == 10 and one["Received qty"] is None and one["GRN"] == "No"
    assert one["PO rate"] == 100.0 and one["PO line value (excl. GST)"] == 1000.0
    assert one["Requester"] == s["requester"].name and one["Project / charged to"]
    assert one["RFQ"] == "Yes" and one["RFQ no."] == s["rfq1"].rfq_number
    assert one["PR link"] == "Open PR"


def test_store_gate_closed_and_received_show_in_the_sheet(client, db, world):
    s = world
    po1 = db.get(P2PPurchaseOrder, s["po1"].id)
    po1.store_release_required = True  # approved before 2026-12-09, store release never recorded (final approval now records it)
    db.commit()
    _, rows = _sheet(_get(client, _admin(db)))
    row = next(r for r in rows if r["PO no."] == po1.po_number)
    assert row["Current stage"] == "Approved - not yet sent to store" and row["Sent to store"] is None
    po1.released_to_store_at = datetime.now(timezone.utc)
    po1.closed_at = datetime.now(timezone.utc)
    po1.status = "fulfilled"
    po1.items[0].closed_short_qty = 10
    db.commit()
    _, rows = _sheet(_get(client, _admin(db)))
    row = next(r for r in rows if r["PO no."] == po1.po_number)
    assert row["Current stage"] == "Short-closed" and row["Closed short qty"] == 10 and row["Balance"] == 0
    assert row["Sent to store"] is not None


def test_summary_sheet_counts_lines_not_rows(client, db, world):
    wb = load_workbook(BytesIO(_get(client, _admin(db)).content))
    assert wb.sheetnames == ["Summary", "Purchase tracking"]
    ws = wb["Summary"]
    cells = {c.value: ws.cell(row=c.row + 1, column=c.column).value for r in ws.iter_rows(min_row=5, max_row=16) for c in r
             if isinstance(c.value, str) and c.value in {"Requisition lines", "With RFQ", "PO approved", "Closed short"}}
    # Three requisitions, no drafts: every line once, however many POs it is on (line A is on two).
    assert cells["Requisition lines"] == db.query(P2PRequestItem).count()
    assert cells["With RFQ"] == 2 and cells["PO approved"] == 1  # lines A and B have an RFQ; only line A has an approved PO
    assert cells["Closed short"] == 0
    texts = {c.value for r in ws.iter_rows() for c in r if isinstance(c.value, str)}
    assert {"By line status", "By purchaser"} <= texts


# ── prices ──────────────────────────────────────────────────────────────────

def test_prices_are_blank_and_headed_without_the_price_switches(client, db, world):
    user = _role_user(db, VIEW + PO_NO_PRICES + RFQ_NO_PRICES)  # tabs yes, Prices switches no
    headers, rows = _sheet(_get(client, user))
    assert "PO rate (hidden - no price access)" in headers and "PO line value (hidden - no price access)" in headers
    assert "Quoted rate (hidden - no price access)" in headers
    po_rate, po_value, quoted = _col(headers, "PO rate"), _col(headers, "PO line value"), _col(headers, "Quoted rate")
    assert any(r["PO no."] for r in rows)
    assert all(r[po_rate] is None and r[po_value] is None and r[quoted] is None for r in rows)


def test_prices_show_with_the_switches_and_split_by_tab(client, db, world):
    po_only = _role_user(db, VIEW + PO_PRICES + RFQ_NO_PRICES)
    headers, rows = _sheet(_get(client, po_only))
    assert "PO rate" in headers and "Quoted rate (hidden - no price access)" in headers
    assert {r["PO rate"] for r in rows if r["PO no."]} == {100.0, 90.0}
    both = _role_user(db, VIEW + PO_PRICES + RFQ_PRICES)
    headers, _ = _sheet(_get(client, both))
    assert "Quoted rate" in headers and "PO rate" in headers


def test_prices_stay_hidden_for_a_user_who_does_not_hold_the_price_tabs_at_all(client, db, world):
    """Fail-closed: M.I.S access alone is not a reason to see PO or quote rates (a plain sees_prices() would let
    a user without the tab through, as a lookup)."""
    headers, rows = _sheet(_get(client, _role_user(db, VIEW)))
    assert "PO rate (hidden - no price access)" in headers and "Quoted rate (hidden - no price access)" in headers
    assert any(r["PO no."] for r in rows) and all(r[_col(headers, "PO rate")] is None for r in rows)


def test_existing_mis_export_blanks_po_value_without_po_prices(client, db, world):
    s = world
    row = db.get(P2PRequest, s["pr"].id)
    row.po_value = 54321.0
    db.commit()
    params = {"period": "custom", "date_from": (date.today() - timedelta(days=2)).isoformat(),
              "date_to": (date.today() + timedelta(days=1)).isoformat()}

    def po_value_of(user):
        r = client.get(MIS_EXPORT, params=params, headers=auth_header(user))
        assert r.status_code == 200, r.text
        ws = load_workbook(BytesIO(r.content))["PR Details"]
        headers = [c.value for c in ws[4]]
        col = next(i for i, h in enumerate(headers) if h and h.startswith("PO Value"))
        values = [rr[col].value for rr in ws.iter_rows(min_row=5) if rr[0].value == s["pr_no"]]
        return headers[col], values

    plain = _role_user(db, ["p2p:mis:view", "p2p:mis:export"] + PO_NO_PRICES)
    head, values = po_value_of(plain)
    assert head == "PO Value (hidden - no price access)" and all(v in (None, "") for v in values)
    priced = _role_user(db, ["p2p:mis:view", "p2p:mis:export"] + PO_PRICES)
    head, values = po_value_of(priced)
    assert head == "PO Value" and values == [54321.0]


# ── permissions and data scope ──────────────────────────────────────────────

def test_export_needs_mis_view_and_the_feature(client, db, world):
    only_view = _role_user(db, ["p2p:mis:view"])
    r = _get(client, only_view)
    assert r.status_code == 403 and "Purchase tracking Excel" in r.json()["detail"]
    # A feature grant implies View on its tab, so the feature alone is enough to open the export.
    assert _get(client, _role_user(db, ["p2p:mis.purchase_tracking:export"])).status_code == 200
    nobody = _role_user(db, [])
    assert _get(client, nobody).status_code == 403
    assert client.get(URL).status_code in (401, 403)  # no login


def test_only_the_viewers_data_scope_is_exported(client, db, world):
    s = world
    own = _role_user(db, VIEW + REQUESTER, scope="own")
    # The "own" user raised one requisition; the others (split PR, the second requester's) are out of reach.
    mine = _create_pr(client, own)
    _approve_pr(client, mine)
    _, rows = _sheet(_get(client, own))
    assert {r["PR no."] for r in rows} == {mine["p2p_number"]}
    _, rows = _sheet(_get(client, _role_user(db, VIEW, scope="organization")))
    assert {s["pr_no"], s["other_no"], mine["p2p_number"]} <= {r["PR no."] for r in rows}
    # A user with a scope but no requisition sees an empty sheet, not an error.
    nothing = _role_user(db, VIEW + REQUESTER, scope="own")
    _, rows = _sheet(_get(client, nothing))
    assert rows == []


# ── window, limits and filters ──────────────────────────────────────────────

def test_date_window_limits_have_real_messages(client, db, world):
    admin = _admin(db)
    long = _get(client, admin, date_from=(date.today() - timedelta(days=400)).isoformat(), date_to=date.today().isoformat())
    assert long.status_code == 422 and "366" in long.json()["detail"] and "shorter range" in long.json()["detail"]
    backwards = _get(client, admin, date_from="2026-05-02", date_to="2026-05-01")
    assert backwards.status_code == 422 and "after" in backwards.json()["detail"]
    ok = _get(client, admin, date_from=(date.today() - timedelta(days=365)).isoformat(), date_to=date.today().isoformat())
    assert ok.status_code == 200
    assert "purchase-tracking_" in ok.headers["content-disposition"] and ".xlsx" in ok.headers["content-disposition"]


def test_default_window_is_the_last_90_days(client, db, world):
    s = world
    row = db.get(P2PRequest, s["pr"].id)
    row.created_at = datetime.now(timezone.utc) - timedelta(days=120)
    db.commit()
    _, rows = _sheet(_get(client, _admin(db)))
    assert s["pr_no"] not in {r["PR no."] for r in rows}
    _, rows = _sheet(_get(client, _admin(db), date_from=(date.today() - timedelta(days=200)).isoformat()))
    assert s["pr_no"] in {r["PR no."] for r in rows}


def test_row_limit_is_refused_with_how_to_narrow_it(client, db, world, monkeypatch):
    monkeypatch.setattr(purchase_tracking, "MAX_ROWS", 3)
    r = _get(client, _admin(db))
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert "rows match" in detail and "at most 3" in detail and "shorter date range" in detail


def test_bad_filter_values_are_refused_with_the_valid_ones(client, db, world):
    admin = _admin(db)
    r = _get(client, admin, pr_status="nonsense")
    assert r.status_code == 422 and "submitted" in r.json()["detail"]
    r = _get(client, admin, line_state="nonsense")
    assert r.status_code == 422 and "po_in_approval" in r.json()["detail"]


def test_filters_narrow_the_rows(client, db, world):
    s = world
    admin = _admin(db)
    _, rows = _sheet(_get(client, admin, line_state="po_in_approval"))
    assert {r["PO no."] for r in rows} == {s["po2"].po_number}
    _, rows = _sheet(_get(client, admin, vendor_id=777))
    assert {r["PO no."] for r in rows} == {s["po2"].po_number}
    _, rows = _sheet(_get(client, admin, buyer_id=s["b1"].id))  # RFQ-1's buyer: line A's two POs
    assert {r["PO no."] for r in rows} == {s["po1"].po_number, s["po3"].po_number}
    _, rows = _sheet(_get(client, admin, pr_status="submitted"))
    assert {r["PR no."] for r in rows} == {s["waiting_no"]}


# ── no N+1 ──────────────────────────────────────────────────────────────────

def _count_queries(db, fn):
    statements = []

    def before(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", before)
    try:
        fn()
    finally:
        event.remove(engine, "before_cursor_execute", before)
    return len(statements)


def test_number_of_queries_does_not_grow_with_the_rows(client, db, world):
    s = world
    admin = _admin(db)
    # Warm the permission / settings caches so the comparison is about the data, not first-use lookups.
    _sheet(_get(client, admin))
    small = _count_queries(db, lambda: _sheet(_get(client, admin)))
    item = master_item(db, "Extra plate for tracking", code="TRK-X", uom="Nos")
    for k in range(4):
        pr = _create_pr(client, s["req"], items=[{"store_item_id": item.id, "quantity": 3 + k, "project_inhouse": "Project"},
                                                  {"store_item_id": item.id, "quantity": 1, "project_inhouse": "Project"}])
        _approve_pr(client, pr)
        row = db.get(P2PRequest, pr["id"])
        for line in row.items:
            _po(db, row, line, 1, f"PO-TRK-{pr['id']}-{line.id}", buyer=s["b0"], rfq=s["rfq1"], approval="approved")
    big = _count_queries(db, lambda: _sheet(_get(client, admin)))
    _, rows = _sheet(_get(client, admin))
    assert len(rows) >= 8 + 5
    assert big <= small + 2, f"{small} queries for the small workbook, {big} after adding 8 lines / 8 POs"
