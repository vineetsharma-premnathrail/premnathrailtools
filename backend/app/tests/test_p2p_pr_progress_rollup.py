"""One procurement status per requisition on the list (2026-11-27): the least-advanced open line decides."""
from app.modules.p2p.line_progress import LineProgress, pr_rollup


def _lp(i: int, state: str) -> LineProgress:
    return LineProgress(pr_item_id=i, buy_qty=1, short_closed_qty=0, ordered_qty=0, released_qty=0, accepted_qty=0,
                        rejected_qty=0, open_to_order=0, pending_receipt=0, state=state, state_label=state)


def _roll(*states: str):
    return pr_rollup({i: _lp(i, s) for i, s in enumerate(states)})


def test_no_lines_gives_nothing():
    assert pr_rollup({}) is None


def test_single_line_follows_its_stage_without_a_note():
    assert _roll("to_quote") == ("to_quote", "PR approved - with purchaser", None)
    assert _roll("awarded")[1] == "Vendor selected"
    assert _roll("with_vendor")[1] == "PO created - with vendor"
    assert _roll("received")[1] == "GRN complete"


def test_the_least_advanced_open_line_decides_and_the_note_counts_lines():
    stage, label, note = _roll("received", "awarded", "with_vendor")
    assert (stage, label) == ("awarded", "Vendor selected")
    assert note == "3 lines: 2 ordered, 1 received"


def test_lines_done_from_stock_or_closed_short_do_not_hold_the_pr_back():
    assert _roll("issued_from_stock", "received")[0] == "received"
    assert _roll("short_closed", "partly_received")[0] == "partly_received"
    assert _roll("issued_from_stock", "issued_from_stock")[0] == "issued_from_stock"
    assert _roll("short_closed", "issued_from_stock")[0] == "short_closed"
