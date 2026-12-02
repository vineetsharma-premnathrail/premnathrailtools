"""Security alerts: tell the portal admin and every Partner when someone changes
something that gives power or moves money (roles and permissions, vendor bank
details, department / plant heads, approval workflows).

These are direct notifications (core/notification_events.register_direct): the
code names the recipients (the one portal admin and every active Partner), a
role never changes it: they are kind "security", which utils/notifications always
delivers on the bell AND Microsoft Teams, whatever a role's channels, a person's own
override or "notifications off" say (an alert that can be silenced is no alert).

`alert_security(...)` is called AFTER the change has committed. It never raises:
a failed alert is logged and must never fail the user's action. The text holds
names and what changed only - never a secret or a full bank number (long digit
runs are masked as a second line of defence).

Auto-imported with the rest of core/events (pkgutil); no registry edit needed."""
import logging
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.notification_events import direct_spec, register_direct

logger = logging.getLogger(__name__)

BELL_TEAMS = ("bell", "teams")

ROLE_CHANGE = "security_role_change"
USER_ACCESS = "security_user_access"
VENDOR_BANK = "security_vendor_bank"
ORG_CHANGE = "security_org_change"
WORKFLOW_CHANGE = "security_workflow_change"

_RECIPIENT = "The portal admin and every Director"

register_direct(
    "organization", ROLE_CHANGE, "Security alert: role changed", _RECIPIENT,
    "someone creates, edits, copies or deletes a role, changes who holds a role, or widens a role's data access",
    default_channels=BELL_TEAMS, kind="security",
)
register_direct(
    "organization", USER_ACCESS, "Security alert: a person's access changed", _RECIPIENT,
    "someone changes a person's roles, extra permissions, personal data access, plants or approval-head flags",
    default_channels=BELL_TEAMS, kind="security",
)
register_direct(
    "accounts", VENDOR_BANK, "Security alert: vendor bank details", _RECIPIENT,
    "a vendor's bank details are first entered, a change is asked for, approved, rejected or withdrawn "
    "(names and fields only, never the account number)",
    default_channels=BELL_TEAMS, kind="security",
)
register_direct(
    "organization", ORG_CHANGE, "Security alert: department / plant heads changed", _RECIPIENT,
    "a department head, reporting manager, plant head or manager, or a plant's user assignment is changed",
    default_channels=BELL_TEAMS, kind="security",
)
register_direct(
    "organization", WORKFLOW_CHANGE, "Security alert: approval workflow changed", _RECIPIENT,
    "an approval workflow is saved with stages removed, switched off or reset",
    default_channels=BELL_TEAMS, kind="security",
)

# A run of this many digits is never a name or what-changed text; it could be an
# account number, so it is masked down to its last four digits.
_LONG_DIGITS = re.compile(r"\d{8,}")


def _mask_digits(text: str) -> str:
    return _LONG_DIGITS.sub(lambda m: "****" + m.group(0)[-4:], text or "")


def security_recipients(db: Session) -> list:
    """The portal admin(s) and every active Partner, each once. The person who
    made the change is NOT left out: the others must see it, and so must a
    Partner who did it themselves."""
    from app.modules.main.models.user import User

    admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
    partners = db.query(User).filter(User.is_partner.is_(True), User.is_active.is_(True)).all()
    return list({u.id: u for u in [*admins, *partners]}.values())


# The same alert text to the same person inside this window is sent once (a request / withdraw loop must not
# flood the Partners). A different text - another field, another person, another amount of change - is never merged.
COALESCE_MINUTES = 10


def security_keys_changed(old: dict | None, new: dict | None) -> list[str]:
    """Notification settings (role.notification_events or a person's overrides) of OUR alert types that differ."""
    old, new = old or {}, new or {}
    def seen(d: dict, k: str):
        return sorted(d[k] or []) if k in d else None  # "not set" and "set to nothing (off)" are different

    return sorted(k for k in set(old) | set(new) if "direct:security_" in k and seen(old, k) != seen(new, k))


def _already_sent(db: Session, user_id: int, event_key: str, title: str, text: str) -> bool:
    from app.modules.main.models.notification import Notification

    cutoff = datetime.now(timezone.utc) - timedelta(minutes=COALESCE_MINUTES)
    return db.query(Notification.id).filter(
        Notification.user_id == user_id, Notification.notification_type == event_key,
        Notification.entity_type == "security_alert", Notification.title == title, Notification.message == text,
        Notification.created_at >= cutoff,
    ).first() is not None


def alert_security(db: Session, event_key: str, title: str, body: str, link: str | None = None, actor=None,
                   extra_recipients=None) -> int:
    """Notify the admin and the Partners about a security-relevant change.

    event_key: one of the module constants above (the notification type).
    link: optional page to open (a path such as "/dashboard/organization/roles"); added to the text.
    actor: the user who made the change; named in the text, still notified.
    extra_recipients: more people who must hear about it (e.g. a Partner who was just removed).
    The same text to the same person within COALESCE_MINUTES is skipped.
    Returns how many people were notified. Never raises."""
    try:
        if not direct_spec(event_key):
            logger.error("alert_security: '%s' is not a registered security alert type.", event_key)
            return 0
        from app.utils.notifications import notify_user

        who = (getattr(actor, "name", None) or getattr(actor, "email", None)) if actor is not None else None
        text = _mask_digits(body).strip()
        if who and who not in text:
            text += f" Done by {who}."
        if link:
            text += f" Open: {link}"
        recipients = {u.id: u for u in security_recipients(db)}
        for u in extra_recipients or []:
            if u is not None and getattr(u, "id", None) is not None and getattr(u, "is_active", True):
                recipients.setdefault(u.id, u)
        title = _mask_digits(title)[:255]
        sent = 0
        for uid in recipients:
            if _already_sent(db, uid, event_key, title, text):
                continue
            notify_user(db, uid, title, text, event_key, entity_type="security_alert")
            sent += 1
        db.commit()
        return sent
    except Exception:
        logger.exception("Security alert '%s' could not be sent.", event_key)
        try:
            db.rollback()
        except Exception:
            logger.exception("Rollback after a failed security alert also failed.")
        return 0
