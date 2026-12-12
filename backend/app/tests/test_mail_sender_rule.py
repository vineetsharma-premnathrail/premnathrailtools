"""Which mailbox a portal mail goes out from (owner, 2026-12-12): the shared service mailbox
(SENDER_EMAIL) only for the Service module; every other mail from the person whose action caused it;
nothing caused by a person (a scheduled job) -> no email, the bell still goes."""
import pytest

from app.core import audit_context
from app.core.config import settings
from app.modules.main.models.notification import Notification
from app.utils import email as email_mod
from app.utils import notifications as notif_mod
from app.utils.email import mail_from
from app.tests.test_hr_time_on_record_leave import make_user


@pytest.fixture
def service_box(monkeypatch):
    monkeypatch.setattr(settings, "SENDER_EMAIL", "service@example.com")


@pytest.fixture
def acting():
    """Run as if inside a request made by `user` (what the auth dependency sets)."""
    tokens = []

    def _as(user):
        tokens.append(audit_context._request_state.set({}))
        audit_context.set_current_user_id(user.id)
    yield _as
    for t in reversed(tokens):
        audit_context._request_state.reset(t)


def test_service_module_uses_the_service_mailbox(db, service_box):
    assert mail_from("erp", db) == ("service@example.com", email_mod.SERVICE_SENDER_NAME)


def test_service_module_without_service_mailbox_sends_nothing(db, monkeypatch):
    monkeypatch.setattr(settings, "SENDER_EMAIL", "")
    assert mail_from("erp", db) is None


@pytest.mark.parametrize("module", ["p2p", "crm", "hr", "organization", "projects"])
def test_other_modules_send_from_the_acting_user(db, service_box, acting, module):
    u = make_user(db, "sender.person@premnathrail.com")
    u.name = "Sender Person"
    db.commit()
    acting(u)
    assert mail_from(module, db) == ("sender.person@premnathrail.com", "Sender Person")


def test_no_acting_user_means_no_mail_outside_service(db, service_box):
    assert mail_from("p2p", db) is None  # a scheduled job: never the service mailbox


def test_inactive_acting_user_sends_nothing(db, service_box, acting):
    u = make_user(db, "gone.person@premnathrail.com")
    u.is_active = False
    db.commit()
    acting(u)
    assert mail_from("crm", db) is None


def _register(monkeypatch, module, ntype):
    """A direct notification of `module` that goes to the bell and by email."""
    from app.core import notification_events as ne
    key = f"direct:{ntype}"
    monkeypatch.setitem(ne.EVENTS.setdefault(module, {}), key, {
        "label": "Test", "trigger": "t", "access": None, "kind": "info", "default_channels": ["bell", "email"],
        "audience": "direct", "recipient": "x"})
    monkeypatch.setitem(ne.DIRECT_BY_TYPE, ntype, (module, key))


def test_scheduled_direct_notification_rings_the_bell_but_sends_no_mail(db, service_box, monkeypatch):
    _register(monkeypatch, "p2p", "zz_test_reminder")
    queued = []
    monkeypatch.setattr(notif_mod, "_email_after_commit", lambda db, job: queued.append(job))
    to = make_user(db, "reminded.person@premnathrail.com")
    db.commit()
    notif_mod.notify_user(db, to.id, "Reminder", "Due today", "zz_test_reminder")
    db.flush()
    assert queued == []
    assert db.query(Notification).filter_by(user_id=to.id, notification_type="zz_test_reminder").count() == 1


def test_direct_notification_goes_from_the_acting_user(db, service_box, acting, monkeypatch):
    _register(monkeypatch, "p2p", "zz_test_assign")
    queued = []
    monkeypatch.setattr(notif_mod, "_email_after_commit", lambda db, job: queued.append(job))
    actor = make_user(db, "assigner.person@premnathrail.com")
    to = make_user(db, "assignee.person@premnathrail.com")
    db.commit()
    acting(actor)
    notif_mod.notify_user(db, to.id, "Assigned", "A line is yours", "zz_test_assign")
    assert len(queued) == 1 and queued[0][-1][0] == "assigner.person@premnathrail.com"
    assert queued[0][3] == "assignee.person@premnathrail.com"


def test_service_direct_notification_uses_the_service_mailbox_even_from_a_job(db, service_box, monkeypatch):
    _register(monkeypatch, "erp", "zz_test_sr_sla")
    queued = []
    monkeypatch.setattr(notif_mod, "_email_after_commit", lambda db, job: queued.append(job))
    to = make_user(db, "service.engineer@premnathrail.com")
    db.commit()
    notif_mod.notify_user(db, to.id, "SLA at risk", "SR-1", "zz_test_sr_sla")
    assert len(queued) == 1 and queued[0][-1][0] == "service@example.com"
