"""RFQ "CC" list (owner, 2026-11-26): the buyer names people who are told when the RFQ goes out to vendors. They are informed
(bell + email + Teams by the channels of type rfq_notify), may open the RFQ read-only whatever their data scope, approve nothing and
are never copied on the vendor's email. Spec acceptance 1."""
from datetime import date, timedelta

from app.core.config import settings
from app.modules.main.models.notification import Notification
from app.tests.p2p_desk_helpers import RFQS, h, plain_user, vendor, world
from app.tests.test_p2p_requests import (  # noqa: F401 - _sqlite_number_series is an autouse fixture
    _sqlite_number_series, make_user,
)

VIEW_RFQ = ["p2p:rfq:view", "p2p:rfq.comparison:view"]


def _cc(db, tag):
    return plain_user(db, f"cc.{tag}@premnathrail.com", VIEW_RFQ)


def _notices(db, uid):
    return db.query(Notification).filter(Notification.user_id == uid, Notification.notification_type == "rfq_notify").all()


def test_create_keeps_the_cc_list_without_the_buyer_and_duplicates(client, db):
    w = world(client, db, "cc1")
    other = _cc(db, "c1")
    r = client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": [other.id, other.id, w["buyer"].id]}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    people = r.json()["notify_people"]
    assert [p["user_id"] for p in people] == [other.id] and people[0]["name"]
    # RFQ is locked already, so the person is told at once.
    assert people[0]["notified_at"] and len(_notices(db, other.id)) == 1


def test_draft_rfq_notifies_nobody_until_it_is_submitted(client, db):
    from app.modules.p2p.models.rfq import RFQ
    w = world(client, db, "cc2")
    # A second RFQ of the buyer's own, still a draft, made with the CC list in the create call.
    other = _cc(db, "c2")
    row = db.get(RFQ, w["rfq_id"])
    row.status = "draft"
    db.commit()
    r = client.post(RFQS, json={"p2p_request_id": w["pr_id"], "notify_user_ids": [other.id, w["buyer"].id]}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == w["rfq_id"]  # the buyer's open draft is reused
    assert [p["user_id"] for p in body["notify_people"]] == [other.id]
    assert body["notify_people"][0]["notified_at"] is None and _notices(db, other.id) == []


def test_cc_validation_names_the_problem(client, db):
    w = world(client, db, "cc3")
    inactive = _cc(db, "c3a")
    inactive.is_active = False
    db.commit()
    url = f"{RFQS}/{w['rfq_id']}/notify-people"
    r = client.put(url, json={"user_ids": [inactive.id]}, headers=h(w["buyer"]))
    assert r.status_code == 400 and "no longer active" in r.json()["detail"] and "Remove them and save again" in r.json()["detail"]
    many = [_cc(db, f"m{n}").id for n in range(26)]
    r = client.put(url, json={"user_ids": many}, headers=h(w["buyer"]))
    assert r.status_code == 400 and "26 people" in r.json()["detail"] and "at most 25" in r.json()["detail"]


def test_cc_person_reads_the_rfq_read_only_but_cannot_act(client, db):
    w = world(client, db, "cc4")
    cc = _cc(db, "c4")
    cc.data_access_scopes = {"p2p": "own"}  # outside the RFQ's data scope
    db.commit()
    client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": [cc.id]}, headers=h(w["buyer"]))
    got = client.get(f"{RFQS}/{w['rfq_id']}", headers=h(cc))
    assert got.status_code == 200, got.text
    assert client.get(f"{RFQS}/{w['rfq_id']}/comparison", headers=h(cc)).status_code == 200
    # An action route keeps the data scope (and the grant): no pass for a CC person.
    denied = client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": []}, headers=h(cc))
    assert denied.status_code == 403
    stranger = _cc(db, "c4x")
    stranger.data_access_scopes = {"p2p": "own"}
    db.commit()
    assert client.get(f"{RFQS}/{w['rfq_id']}", headers=h(stranger)).status_code == 403


def test_submit_puts_the_cc_people_in_cc_of_every_vendor_mail(client, db, monkeypatch):
    """Owner, 2026-12-03: the CC people are in CC of each vendor's RFQ mail (no separate email), plus a bell notice."""
    from app.modules.p2p.models.rfq import RFQ
    w = world(client, db, "cc5")
    row = db.get(RFQ, w["rfq_id"])
    row.status, row.quote_due_date = "draft", None
    db.commit()
    cc1, cc2 = _cc(db, "c5a"), _cc(db, "c5b")
    vendors = [vendor(db, f"V-CC5{n}", f"Mail vendor {n}", email=f"v{n}@vendor.test") for n in (1, 2, 3)]
    sent = []

    ccs = []

    async def fake(sender, subject, html, to_email, to_name, extra_attachments=None, sender_name="", reply_to=None, cc=None):
        sent.append(to_email)
        ccs.append(sorted(a for a, _ in (cc or [])))
        return True, ""

    monkeypatch.setattr(settings, "SENDER_EMAIL", "erp@premnathrail.com")
    monkeypatch.setattr("app.modules.p2p.rfq_mail._send_graph_mail", fake)

    async def no_mail(*_a, **_k):  # the CC notice's own email channel: nothing leaves the test
        return True, ""

    monkeypatch.setattr("app.core.notify_rules._send_graph_mail", no_mail)
    due = (date.today() + timedelta(days=3)).isoformat()
    assert client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": [cc1.id, cc2.id]}, headers=h(w["buyer"])).status_code == 200
    assert _notices(db, cc1.id) == []  # still a draft
    assert client.put(f"{RFQS}/{w['rfq_id']}/invites", json={"vendor_ids": [v.id for v in vendors], "quote_due_date": due}, headers=h(w["buyer"])).status_code == 200
    client.patch(f"{RFQS}/{w['rfq_id']}", json={"late_delivery_clause": "0.5% per week"}, headers=h(w["buyer"]))
    sub = client.post(f"{RFQS}/{w['rfq_id']}/submit", headers=h(w["buyer"]))
    assert sub.status_code == 200, sub.text
    assert sorted(sent) == ["v1@vendor.test", "v2@vendor.test", "v3@vendor.test"]
    assert all(c == sorted([cc1.email, cc2.email]) for c in ccs)  # every vendor mail has both in CC
    for cc in (cc1, cc2):
        notes = _notices(db, cc.id)
        assert len(notes) == 1 and "for your information" in notes[0].title and "not an approver" in notes[0].message
    assert all(p["notified_at"] for p in sub.json()["notify_people"])


def test_only_the_rfq_owner_changes_the_cc_list(client, db):
    w = world(client, db, "cc6")
    other_buyer = make_user(db, "cc.otherbuyer@premnathrail.com", assigned_apps=("purchase",))
    r = client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": []}, headers=h(other_buyer))
    assert r.status_code == 403 and "belongs to" in r.json()["detail"]
    nobody = plain_user(db, "cc.nobody@premnathrail.com")
    assert client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": []}, headers=h(nobody)).status_code == 403


def test_person_without_rfq_view_is_told_without_a_link(client, db):
    """Owner, 2026-11-30: anyone active may be copied; without View on R.F.Q they get the notice (bell + email + Teams)
    with no link to the RFQ, someone with View gets the link."""
    w = world(client, db, "cc7")  # the RFQ is already sent, so people added are told at once
    blind = plain_user(db, "cc.c7blind@premnathrail.com")  # no R.F.Q view
    seeing = _cc(db, "c7see")
    r = client.put(f"{RFQS}/{w['rfq_id']}/notify-people", json={"user_ids": [blind.id, seeing.id]}, headers=h(w["buyer"]))
    assert r.status_code == 200, r.text
    assert all(p["notified_at"] for p in r.json()["notify_people"])
    (note,) = _notices(db, blind.id)
    assert note.entity_type is None and note.entity_id is None and "for your information" in note.title
    (note,) = _notices(db, seeing.id)
    assert note.entity_type == "rfq" and note.entity_id == w["rfq_id"]
