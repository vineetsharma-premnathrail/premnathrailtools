"""Accounts POs and the store (spec 2.7): a PO uploaded by Accounts (store_release_required) cannot be received until it
is with the store - since 2026-12-09 that happens automatically with its final approval; a PO Accounts closed stays "fulfilled"
when a GRN is reversed; PO tracking has the matching stages."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.modules.accounts.models.internal_order import InternalOrder
from app.modules.accounts.services import cash_position
from app.modules.accounts.services.controlling import io_commitments
from app.modules.main.models.user import User
from app.modules.p2p.models.goods_receipt import P2PGoodsReceipt
from app.modules.p2p.models.purchase_order import P2PPurchaseOrder
from app.modules.p2p.po_tracking import OPEN_STAGES, STAGES, load_infos, stage_of
from app.modules.p2p.routes.goods_receipts import _sync_po_and_pr_status
from app.tests import test_p2p_multi_buyer_receiving as _mbr
from app.tests.test_p2p_multi_buyer_receiving import GRNS, _receive
from app.tests.test_p2p_requests import _sqlite_number_series, auth_header  # noqa: F401 — _sqlite_number_series is an autouse fixture

TRACKING = "/api/v1/p2p/po-reports/tracking"
split = _mbr.split  # fixture: one requisition, two POs, two buyers


def _desk_po(db, po, *, moved: bool):
    po.store_release_required = True
    po.released_to_store_at = datetime.now(timezone.utc) if moved else None
    db.commit()
    return po


def _pending_ids(client, user):
    r = client.get(f"{GRNS}/pending-purchase-orders", headers=auth_header(user))
    assert r.status_code == 200, r.text
    return {p["id"] for p in r.json()}


# ── the gate ────────────────────────────────────────────────────────────────

def test_desk_po_is_blocked_until_its_approval_has_sent_it_to_the_store(client, db, split):
    s = split
    # Approval engine says released but the store release was never recorded (e.g. approved before 2026-12-09): still blocked.
    _desk_po(db, s["po1"], moved=False)
    r = _receive(client, s["po1"], s["b1"], 5)
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert s["po1"].po_number in detail and "is not with the store yet" in detail
    assert "goes there when its approval is complete" in detail and "purchaser" in detail and "follow up the approval" in detail
    assert "Move to GRN" not in detail and "not sent to the store yet" not in detail and "PO Desk" not in detail
    assert db.query(P2PGoodsReceipt).count() == 0


def test_blocked_message_names_the_purchaser_to_follow_up_the_approval(client, db, split, monkeypatch):
    """Owner, 2026-12-09: no manual Move to GRN any more; the store is told to ask the PO's purchaser to follow up the approval."""
    s = split
    buyer = User(email="grn.buyer@premnathrail.com", name="Buyer Bhavna", role="user", is_active=True, assigned_apps=[])
    db.add(buyer)
    db.commit()
    monkeypatch.setattr("app.modules.p2p.po_terms.po_buyer_id", lambda _db, _po: buyer.id)
    _desk_po(db, s["po1"], moved=False)
    r = _receive(client, s["po1"], s["b1"], 5)
    assert r.status_code == 409 and "Buyer Bhavna" in r.json()["detail"] and "follow up the approval" in r.json()["detail"]
    assert "Move to GRN" not in r.json()["detail"]


def test_desk_po_can_be_received_after_move_to_store(client, db, split):
    s = split
    _desk_po(db, s["po1"], moved=True)
    assert _receive(client, s["po1"], s["b1"], 10).status_code == 200
    db.expire_all()
    assert db.get(P2PPurchaseOrder, s["po1"].id).status == "fulfilled"


def test_unmoved_desk_po_is_not_in_the_pending_list_until_moved(client, db, split):
    s = split
    assert s["po1"].id in _pending_ids(client, s["b1"])  # a normal released PO: listed
    _desk_po(db, s["po1"], moved=False)
    assert s["po1"].id not in _pending_ids(client, s["b1"])
    s["po1"].released_to_store_at = datetime.now(timezone.utc)
    db.commit()
    assert s["po1"].id in _pending_ids(client, s["b1"])


def test_normal_po_is_unchanged_by_the_gate(client, db, split):
    """Legacy / Tally / Before-PO POs have store_release_required False: approval alone releases them."""
    s = split
    assert s["po1"].store_release_required is False
    assert _receive(client, s["po1"], s["b1"], 4).status_code == 200


def test_gate_does_not_hide_the_approval_reason(client, db, split):
    """A desk PO still in approval says it is waiting for its approvers, not 'send to store'."""
    s = split
    _desk_po(db, s["po2"], moved=False)  # po2 is still in approval
    r = _receive(client, s["po2"], s["b2"], 1)
    assert r.status_code == 409 and "waiting for its approvers" in r.json()["detail"]


def test_grn_needs_the_store_grn_permission(client, db, split):
    """Permission-denied case: no Store > GRN grant means no GRN, whatever the PO state."""
    s = split
    nobody = User(email="grn.nobody@premnathrail.com", name="Nobody", role="user", is_active=True, assigned_apps=[],
                  granular_permissions=["p2p:purchase_orders:view"])
    db.add(nobody)
    db.commit()
    assert client.get(f"{GRNS}/pending-purchase-orders", headers=auth_header(nobody)).status_code == 403
    assert _receive(client, s["po1"], nobody, 1).status_code == 403


# ── closed POs ──────────────────────────────────────────────────────────────

def _close(db, po, short):
    po.closed_at = datetime.now(timezone.utc)
    po.close_reason = "Vendor will not supply the rest"
    po.status = "fulfilled"
    for it in po.items:
        it.closed_short_qty = short
    db.commit()


def test_closed_po_stays_fulfilled_when_a_grn_is_reversed(client, db, split):
    s = split
    assert _receive(client, s["po1"], s["b1"], 6).status_code == 200
    db.expire_all()
    po = db.get(P2PPurchaseOrder, s["po1"].id)
    assert po.status == "partially_fulfilled"
    _close(db, po, short=4)

    grn = db.query(P2PGoodsReceipt).filter_by(purchase_order_id=po.id).one()
    grn.status = "reversed"  # what a reversal leaves behind: nothing accepted any more
    db.commit()
    _sync_po_and_pr_status(db, po, s["b1"].id)
    db.commit()
    db.expire_all()
    assert db.get(P2PPurchaseOrder, po.id).status == "fulfilled"


def test_open_po_does_drop_back_when_its_grn_is_reversed(client, db, split):
    """Control for the test above: without a close the same reversal does reopen the PO."""
    s = split
    assert _receive(client, s["po1"], s["b1"], 10).status_code == 200
    db.expire_all()
    po = db.get(P2PPurchaseOrder, s["po1"].id)
    assert po.status == "fulfilled"
    grn = db.query(P2PGoodsReceipt).filter_by(purchase_order_id=po.id).one()
    grn.status = "reversed"
    db.commit()
    _sync_po_and_pr_status(db, po, s["b1"].id)
    db.commit()
    assert db.get(P2PPurchaseOrder, po.id).status == "issued"


def test_closed_po_is_not_in_the_pending_list(client, db, split):
    s = split
    _close(db, s["po1"], short=10)
    assert s["po1"].id not in _pending_ids(client, s["b1"])


# ── tracking stages ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("kwargs,stage", [
    ({"store_pending": True}, "approved"),
    ({"closed": True}, "closed"),
    ({"closed": True, "short": True}, "short_closed"),
    ({}, "with_vendor"),
])
def test_stage_rule_for_desk_pos(kwargs, stage):
    status = "fulfilled" if kwargs.get("closed") else "issued"
    assert stage_of(status, True, "po_approved", **kwargs) == stage
    assert stage in STAGES


def test_approved_stage_is_labelled_and_never_chased():
    assert STAGES["approved"] == "Approved - not yet sent to store"
    assert "approved" not in OPEN_STAGES
    # An unreleased PO stays "in approval" even when it is a desk PO.
    assert stage_of("issued", False, "po_raised", store_pending=True) == "in_approval"


@pytest.mark.parametrize("po_status,approval,stage", [
    ("cancelled", "rejected", "rejected"),    # the approvers rejected it
    ("cancelled", "cancelled", "cancelled"),  # taken back / cancelled by the user
    ("cancelled", None, "cancelled"),
    ("draft", "returned", "returned"),        # the approvers sent it back for changes
    ("draft", None, "draft"),
])
def test_rejected_and_returned_are_their_own_stages(po_status, approval, stage):
    assert stage_of(po_status, False, "po_approved", approval=approval) == stage
    assert stage in STAGES
    assert STAGES["rejected"] == "Rejected" and STAGES["returned"] == "Returned for changes"
    assert STAGES["awaiting_po"] == "Awaiting PO (with Accounts)"


def test_load_infos_reads_the_desk_flags(client, db, split):
    s = split
    _desk_po(db, s["po1"], moved=False)
    assert load_infos(db, [s["po1"]])[s["po1"].id].stage == "approved"
    s["po1"].released_to_store_at = datetime.now(timezone.utc)
    db.commit()
    assert load_infos(db, [s["po1"]])[s["po1"].id].stage == "with_vendor"
    _close(db, s["po1"], short=3)
    assert load_infos(db, [s["po1"]])[s["po1"].id].stage == "short_closed"
    for it in s["po1"].items:
        it.closed_short_qty = 0
    db.commit()
    assert load_infos(db, [s["po1"]])[s["po1"].id].stage == "closed"


def test_tracking_list_shows_the_approved_stage(client, db, split):
    s = split
    _desk_po(db, s["po1"], moved=False)
    r = client.get(TRACKING, params={"search": s["po1"].po_number}, headers=auth_header(s["b1"]))
    assert r.status_code == 200, r.text
    row = next(x for x in r.json()["rows"] if x["po_number"] == s["po1"].po_number)
    assert row["stage"] == "approved" and row["stage_label"] == "Approved - not yet sent to store"
    assert r.json()["counts"]["approved"] == 1


# ── finance: a closed PO no longer commits its written-off balance ─────────

def test_closed_po_balance_is_not_a_commitment(client, db):
    from app.modules.p2p.models.purchase_order import P2PPurchaseOrderItem

    io = InternalOrder(code="CAP-CLOSE", name="Closing test order", order_type="capital", status="in_progress")
    db.add(io)
    db.commit()
    po = P2PPurchaseOrder(po_number="PO-CLOSE-1", po_date=date.today(), status="issued", vendor_name="Pune Steels",
                          internal_order_id=io.id, expected_delivery=date.today() + timedelta(days=10))
    po.items = [P2PPurchaseOrderItem(item_name="Steel", quantity=10, unit_price=1000, tax_rate=18)]
    db.add(po)
    db.commit()

    def committed():
        rows = io_commitments(db, [io.id]).get(io.id, [])
        return sum(r["open_value"] for r in rows)

    def forecast():
        cp = cash_position.get_cash_position(db, weeks=13, as_of=date.today())
        return next(r for r in cp["rows"] if r["category"] == "po_commitments")["total"]

    assert committed() == 10_000 and forecast() == pytest.approx(11_800)
    # The desk closes it after 6 were received: 4 x 1000 is written off and no longer committed.
    po.closed_at = datetime.now(timezone.utc)
    po.status = "fulfilled"
    po.items[0].closed_short_qty = 4
    db.commit()
    assert committed() == 6_000 and forecast() == pytest.approx(7_080)
    # A PO that is not closed ignores closed_short_qty (the field only counts once closed_at is set).
    po.closed_at = None
    db.commit()
    assert committed() == 10_000
