"""PR "Notify" list (owner, 2026-11-23): the requester names people of other
departments who are told that the requisition was raised.

  * they get one direct notification when the requisition is submitted (not while it is a draft);
  * they may open the requisition read-only even outside their data scope;
  * an inactive person is refused with a real reason; the requester is never on the list."""
from app.modules.main.models.notification import Notification
from app.tests.p2p_workflow_helpers import set_pr_workflow
from app.tests.test_p2p_manual_pr_lines import _category, _manual_line
from app.tests.test_p2p_requests import (  # noqa: F401 — _sqlite_number_series is an autouse fixture
    BASE, _create_payload, _pr_approvers, _requester, _sqlite_number_series, auth_header, make_user,
)


def _notices(db, user_id):
    return db.query(Notification).filter(Notification.user_id == user_id,
                                         Notification.notification_type == "p2p_request_notify").all()


def _payload(**over):
    return _create_payload(items=[_manual_line()], **over)


def _setup(db, tag):
    _category(db)
    requester = _requester(db, f"req.notify{tag}@premnathrail.com")
    set_pr_workflow(db, [u.id for u in _pr_approvers(db).values()], requester)
    other = make_user(db, f"store.notify{tag}@premnathrail.com", assigned_apps=("p2p",), department="Store")
    return requester, other


def test_submitted_pr_notifies_the_picked_people_and_they_can_open_it(client, db):
    requester, other = _setup(db, "1")
    resp = client.post(BASE, json=_payload(notify_user_ids=[other.id, requester.id]), headers=auth_header(requester))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    people = body["notify_people"]
    # The requester is dropped from their own list.
    assert [p["user_id"] for p in people] == [other.id]
    assert people[0]["department"] == "Store" and people[0]["notified_at"]
    notes = _notices(db, other.id)
    assert len(notes) == 1 and body["p2p_number"] in notes[0].title
    # Opens read-only although it is not theirs.
    got = client.get(f"{BASE}/{body['id']}", headers=auth_header(other))
    assert got.status_code == 200, got.text


def test_draft_notifies_nobody_until_submitted(client, db):
    requester, other = _setup(db, "2")
    resp = client.post(BASE, json=_payload(notify_user_ids=[other.id], save_as_draft=True), headers=auth_header(requester))
    assert resp.status_code == 200, resp.text
    pr = resp.json()
    assert pr["notify_people"][0]["notified_at"] is None
    assert _notices(db, other.id) == []
    sub = client.post(f"{BASE}/{pr['id']}/submit", headers=auth_header(requester))
    assert sub.status_code == 200, sub.text
    assert sub.json()["notify_people"][0]["notified_at"]
    assert len(_notices(db, other.id)) == 1


def test_inactive_person_is_refused_with_the_reason(client, db):
    requester, other = _setup(db, "3")
    other.is_active = False
    db.commit()
    resp = client.post(BASE, json=_payload(notify_user_ids=[other.id]), headers=auth_header(requester))
    assert resp.status_code == 400
    assert "no longer active" in resp.json()["detail"]


def test_notified_person_may_read_but_not_act(client, db):
    # The Notify pass is read-only: an action route (close) still applies the data scope.
    requester, other = _setup(db, "4")
    other.data_access_scopes = {"p2p": "own"}  # outside the requisition's scope
    db.commit()
    pr = client.post(BASE, json=_payload(notify_user_ids=[other.id]), headers=auth_header(requester)).json()
    assert client.get(f"{BASE}/{pr['id']}", headers=auth_header(other)).status_code == 200
    closed = client.post(f"{BASE}/{pr['id']}/close", json={"reason": "test"}, headers=auth_header(other))
    assert closed.status_code == 403, closed.text
    # Someone not on the list, same scope, cannot even read it.
    stranger = make_user(db, "stranger.notify4@premnathrail.com", assigned_apps=("p2p",), department="Store")
    stranger.data_access_scopes = {"p2p": "own"}
    db.commit()
    assert client.get(f"{BASE}/{pr['id']}", headers=auth_header(stranger)).status_code == 403
