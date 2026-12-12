"""PR form (owner, 2026-12-12): an optional Purchaser the requester picks (every line goes to them
instead of its category's purchaser), and item lines read from an Excel file into the form."""
import io

from openpyxl import Workbook

from app.tests.test_p2p_line_buyers import _create, _setup
from app.tests.test_p2p_requests import (  # noqa: F401 — _sqlite_number_series is an autouse fixture
    BASE, _requester, _sqlite_number_series, auth_header,
)
from app.tests.p2p_workflow_helpers import master_item


def test_picked_purchaser_takes_every_line(client, db):
    a, b, req, mat, svc = _setup(db, "pk1")
    r = _create(client, req, [mat, svc], buyer_id=b.id)
    assert r.status_code == 200, r.text
    pr = r.json()
    assert [i["buyer_id"] for i in pr["items"]] == [b.id, b.id]
    assert pr["assigned_buyer_id"] == b.id


def test_no_purchaser_picked_keeps_the_category_rule(client, db):
    a, b, req, mat, svc = _setup(db, "pk2")
    r = _create(client, req, [mat, svc])
    assert r.status_code == 200, r.text
    assert [i["buyer_id"] for i in r.json()["items"]] == [a.id, b.id]


def test_purchaser_must_be_on_the_purchase_desk(client, db):
    _a, _b, req, mat, _svc = _setup(db, "pk3")
    other = _requester(db, "pk3.not.buyer@premnathrail.com")
    r = _create(client, req, [mat], buyer_id=other.id)
    assert r.status_code == 422, r.text
    assert "not a purchaser" in r.json()["detail"]


def test_edit_clearing_purchaser_goes_back_to_categories(client, db):
    a, b, req, mat, svc = _setup(db, "pk4")
    pr = _create(client, req, [mat, svc], buyer_id=b.id, save_as_draft=True).json()
    body = {"purpose": "department", "priority": "standard", "save_as_draft": True, "buyer_id": None,
            "items": [{"id": i["id"], "store_item_id": i["store_item_id"], "quantity": 2, "project_inhouse": "Inhouse"} for i in pr["items"]]}
    r = client.put(f"{BASE}/{pr['id']}", json=body, headers=auth_header(req))
    assert r.status_code == 200, r.text
    assert [i["buyer_id"] for i in r.json()["items"]] == [a.id, b.id]


def test_meta_lists_purchasers(client, db):
    a, b, req, _mat, _svc = _setup(db, "pk5")
    ids = {p["id"] for p in client.get(f"{BASE}/meta", headers=auth_header(req)).json()["purchasers"]}
    assert {a.id, b.id} <= ids
    assert req.id not in ids


def _xlsx(rows):
    wb = Workbook()
    ws = wb.active
    ws.append(["Item Code", "Category *", "Item Name *", "Technical Details", "Make", "Part Code", "UOM *", "Quantity *", "Ship To"])
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _upload(client, user, data):
    return client.post(f"{BASE}/lines-import", headers=auth_header(user),
                       files={"file": ("items.xlsx", data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})


def test_line_import_reads_typed_and_item_master_rows(client, db):
    req = _requester(db, "li1.req@premnathrail.com")
    m = master_item(db, "LI bearing 6205", item_type="material", category="LI bearings")
    r = _upload(client, req, _xlsx([
        ["", "Hydraulics", "Hose", "1/2 inch", "Parker", "", "mtr", 25, "Main plant"],
        [m.item_code, "", "", "", "", "", "", 4, ""],
        [None, None, None, None, None, None, None, None, None],
    ]))
    assert r.status_code == 200, r.text
    lines = r.json()["lines"]
    assert len(lines) == 2
    assert lines[0]["store_item_id"] is None and lines[0]["unit"] == "MTR" and lines[0]["quantity"] == 25
    assert lines[1]["store_item_id"] == m.id and lines[1]["quantity"] == 4


def test_line_import_lists_every_bad_row_and_adds_nothing(client, db):
    req = _requester(db, "li2.req@premnathrail.com")
    r = _upload(client, req, _xlsx([
        ["", "", "Hose", "", "", "", "NOS", 2, ""],
        ["NO-SUCH-CODE", "", "", "", "", "", "", 1, ""],
        ["", "Electrical", "MCB", "", "", "", "NOS", 0, ""],
    ]))
    assert r.status_code == 422, r.text
    d = r.json()["detail"]
    assert "3 row(s)" in d and "Row 2" in d and "Row 3" in d and "Row 4" in d


def test_line_import_template_downloads(client, db):
    req = _requester(db, "li3.req@premnathrail.com")
    r = client.get(f"{BASE}/lines-import/template", headers=auth_header(req))
    assert r.status_code == 200, r.text
    assert r.content[:2] == b"PK"


def test_admin_is_not_a_purchaser_just_by_being_admin(client, db):
    # Owner 2026-12-12: an admin showed in the Purchaser list only because admin passes every check.
    from app.tests.test_p2p_requests import make_user
    _a, _b, req, mat, _svc = _setup(db, "pk6")
    admin = make_user(db, "pk6.admin@premnathrail.com", role="admin")
    ids = {p["id"] for p in client.get(f"{BASE}/meta", headers=auth_header(req)).json()["purchasers"]}
    assert admin.id not in ids
    r = _create(client, req, [mat], buyer_id=admin.id)
    assert r.status_code == 422, r.text
