"""Plain-function helpers for the Design module: document/ECN numbers, the
workflow rules (who may do what to a document, revision or ECN in which
state), the event timeline and notifications.

Every rule lives in one `check_*` function returning a `Denied` (or None),
so the routes enforce exactly what `allowed_*_actions` advertises to the UI —
the frontend never re-derives permissions on its own. Number generation
mirrors app/modules/production/service.py."""
from datetime import date, datetime, timezone
from typing import NamedTuple
from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.core import assignee_rules
from app.modules.design.access import check_signatory_role
from app.modules.design.models.change_notice import DesignChangeNotice
from app.modules.design.models.document import (
    DesignDocument, DesignDocumentRevision, DESIGN_DOCUMENT_TYPES, DESIGN_OPEN_REVISION_STATUSES,
)
from app.modules.design.models.event import DesignEvent
from app.modules.main.models.user import User
from app.utils.notifications import notify_user

DESIGN_APP = "design"
# Revisions sitting with a checker/approver longer than this are "overdue"
# on the dashboard.
OVERDUE_DAYS = 7

REVISION_STATUS_PHRASE = {
    "draft": "still a draft",
    "in_review": "in review",
    "in_approval": "awaiting approval",
    "approved": "approved and waiting for the customer's approval",
    "released": "released",
    "superseded": "superseded",
    "customer_rejected": "rejected by the customer",
}
ECN_STATUS_PHRASE = {
    "draft": "still a draft",
    "submitted": "awaiting approval",
    "approved": "approved",
    "rejected": "rejected",
    "implemented": "released",
    "closed": "closed",
    "cancelled": "cancelled",
}


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------

def _lock_number_series(db: Session, prefix: str) -> None:
    """Transaction-scoped Postgres advisory lock so two concurrent creates
    can't draw the same number (see quality/service.py). Skipped on SQLite
    (tests), which has no advisory locks and no concurrent writers."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:prefix))"), {"prefix": prefix})


def _next_number(db: Session, column, prefix: str) -> str:
    _lock_number_series(db, prefix)
    last = db.query(func.max(column)).filter(column.like(f"{prefix}%")).scalar()
    if last:
        return f"{prefix}{int(last.rsplit('-', 1)[-1]) + 1:04d}"
    return f"{prefix}0001"


def generate_document_number(db: Session, document_type: str) -> str:
    """<TYPE>-[YEAR]-[NUMBER], e.g. DWG-2026-0001 — sequence per type per year."""
    return _next_number(db, DesignDocument.doc_number, f"{DESIGN_DOCUMENT_TYPES[document_type]}-{date.today().year}-")


def generate_ecn_number(db: Session) -> str:
    """ECN-[YEAR]-[NUMBER], sequence scoped per year."""
    return _next_number(db, DesignChangeNotice.ecn_number, f"ECN-{date.today().year}-")


def revision_label(index: int) -> str:
    return f"R{index}"


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_aware(value: datetime | None) -> datetime | None:
    """SQLite hands timestamps back naive; Postgres hands them back aware.
    Normalise so date arithmetic works on both."""
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def days_since(value: datetime | None) -> int:
    value = as_aware(value)
    return max(0, (utcnow() - value).days) if value else 0


def is_admin(user: User) -> bool:
    return user.role == "admin"


def may_delete(user: User, record, tab: str) -> bool:
    """The company delete rule (see app.core.permissions.ensure_can_delete)
    as a yes/no, for the `actions` list the detail pages read: 'Delete' on
    the Design tab AND the user created the record (admins always may)."""
    from app.core.permissions import record_owner_id
    from app.core.permission_registry import can_perform, is_admin_user

    if not can_perform(user, "design", tab, "delete"):
        return False
    if is_admin_user(user):
        return True
    owner = record_owner_id(record)
    return owner is None or owner == user.id


def user_name(user: User | None) -> str | None:
    return (user.name or user.email) if user else None


def users_by_id(db: Session, ids) -> dict[int, User]:
    ids = {i for i in ids if i}
    if not ids:
        return {}
    return {u.id: u for u in db.query(User).filter(User.id.in_(ids)).all()}


def ref(doc: DesignDocument, rev: DesignDocumentRevision | None = None) -> str:
    return f"{doc.doc_number} {rev.revision_label}" if rev else doc.doc_number


def live_revisions(doc: DesignDocument) -> list[DesignDocumentRevision]:
    return [r for r in doc.revisions if not r.is_deleted]


def open_revision(doc: DesignDocument) -> DesignDocumentRevision | None:
    return next((r for r in live_revisions(doc) if r.status in DESIGN_OPEN_REVISION_STATUSES), None)


def released_revision(doc: DesignDocument) -> DesignDocumentRevision | None:
    return next((r for r in live_revisions(doc) if r.status == "released"), None)


def latest_revision(doc: DesignDocument) -> DesignDocumentRevision | None:
    revs = live_revisions(doc)
    return max(revs, key=lambda r: r.revision_index) if revs else None


def ever_released(doc: DesignDocument) -> bool:
    return any(r.status in ("released", "superseded") for r in live_revisions(doc))


def display_status(doc: DesignDocument) -> str:
    """One status for the register: obsolete, released, revising (released
    with a newer revision in progress), or the open revision's own state."""
    if doc.status == "obsolete":
        return "obsolete"
    released = released_revision(doc)
    current = open_revision(doc)
    if released and current:
        return "revising"
    if not released and not current:
        latest = latest_revision(doc)
        if latest and latest.status == "customer_rejected":
            return "customer_rejected"
    if released:
        return "released"
    return current.status if current else "draft"


def add_event(
    db: Session, action: str, actor: User | None, *, document_id: int | None = None,
    revision_id: int | None = None, ecn_id: int | None = None, comment: str | None = None,
    bom_id: int | None = None, bom_revision_id: int | None = None, ecr_id: int | None = None,
    submission_id: int | None = None, request_id: int | None = None,
) -> None:
    db.add(DesignEvent(
        action=action, actor_id=actor.id if actor else None, document_id=document_id,
        revision_id=revision_id, ecn_id=ecn_id, comment=(comment or "").strip() or None,
        bom_id=bom_id, bom_revision_id=bom_revision_id, ecr_id=ecr_id, submission_id=submission_id,
        request_id=request_id,
    ))


def notify(
    db: Session, user_id: int | None, actor: User, title: str, message: str,
    notification_type: str, entity_type: str, entity_id: int, *, teams: bool = False,
) -> None:
    """notify_user, minus the self-notification when the actor is the
    recipient (e.g. an admin approving their own team's request).
    `teams=True` only for approval requests (app-wide rule: Teams push is
    for approvals and reminders; returned/released/approved stay bell-only)."""
    if not user_id or user_id == actor.id:
        return
    notify_user(db, user_id, title, message, notification_type, entity_type=entity_type, entity_id=entity_id, teams=teams)


def get_workflow_user(db: Session, user_id: int, role: str) -> User:
    """Loads a person being named as checker/approver and makes sure they
    can actually act: active, and holding the Design app."""
    person = db.query(User).filter(User.id == user_id).first()
    if not person:
        raise HTTPException(status_code=400, detail=f"The {role} you picked (user #{user_id}) no longer exists — pick someone else.")
    if not person.is_active:
        raise HTTPException(status_code=400, detail=f"{user_name(person)} is deactivated, so they can't act as {role} — pick someone else.")
    if DESIGN_APP not in person.get_apps():
        raise HTTPException(
            status_code=400,
            detail=f"{user_name(person)} doesn't have access to the Design module, so they couldn't open the revision as {role}. "
                   "Pick someone else, or ask an admin to assign them the Design app in Users.",
        )
    return person


def ensure_assignee_rule(db: Session, user: User, key: str, person_id: int | None, current_id: int | None = None) -> None:
    """The role's "Assign to" rule for this field (core/assignee_rules.py,
    keys in core/features/design.py) — checked only when `user` actually
    names someone new (not a default the system filled in)."""
    if not person_id or person_id == current_id:
        return
    person = db.query(User).filter(User.id == person_id).first()
    if person:
        assignee_rules.ensure_allowed(db, user, key, person)


def validate_signatories(db: Session, author_id: int | None, reviewer_id: int | None, approver_id: int | None) -> None:
    """Four-eyes rule for whatever is set: checker and approver are two
    different people with Design access, and neither is the author. With a
    Design team set up, the checker must be a reviewer/head and the approver
    (who releases) the Design head."""
    check_signatory_role(db, reviewer_id, "checker", "checker")
    check_signatory_role(db, approver_id, "approver", "approver")
    author = db.query(User).filter(User.id == author_id).first() if author_id else None
    author_label = user_name(author) or "the author"
    if reviewer_id:
        get_workflow_user(db, reviewer_id, "checker")
        if reviewer_id == author_id:
            raise HTTPException(status_code=400, detail=f"{author_label} wrote this revision, so they can't also be its checker — pick another engineer.")
    if approver_id:
        get_workflow_user(db, approver_id, "approver")
        if approver_id == author_id:
            raise HTTPException(status_code=400, detail=f"{author_label} wrote this revision, so they can't also approve it — pick someone else as approver.")
    if reviewer_id and approver_id and reviewer_id == approver_id:
        raise HTTPException(
            status_code=400,
            detail="The checker and the approver must be two different people — that's the point of the second signature. Pick a different approver.",
        )


# ---------------------------------------------------------------------------
# Workflow rules
# ---------------------------------------------------------------------------

class Denied(NamedTuple):
    status: int
    detail: str


def ensure(denied: "Denied | None") -> None:
    if denied:
        raise HTTPException(status_code=denied.status, detail=denied.detail)


def _is_doc_manager(user: User, doc: DesignDocument) -> bool:
    return is_admin(user) or user.id in (doc.owner_id, doc.created_by_id)


def check_edit_document(user: User, doc: DesignDocument) -> Denied | None:
    if doc.status == "obsolete":
        return Denied(409, f"{doc.doc_number} is obsolete, so its details are frozen. An admin can reactivate it if it's needed again.")
    if not _is_doc_manager(user, doc):
        return Denied(403, f"Only the owner of {doc.doc_number}, the person who created it, or an admin can edit its details.")
    return None


def check_manage_draft(user: User, doc: DesignDocument, rev: DesignDocumentRevision) -> Denied | None:
    """Editing a revision's summary/signatories/files, or submitting it."""
    if doc.status == "obsolete":
        return Denied(409, f"{doc.doc_number} is obsolete — reactivate it before working on {rev.revision_label}.")
    if rev.status != "draft":
        hint = (
            " Recall it to draft first if you need to change something."
            if rev.status in ("in_review", "in_approval")
            else " Start a new revision to make changes — released files are the controlled record and can't be altered."
        )
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)}, so it can't be changed.{hint}")
    if not (_is_doc_manager(user, doc) or user.id == rev.created_by_id):
        return Denied(403, f"Only the author of {ref(doc, rev)}, the document owner, or an admin can change this draft.")
    return None


def check_recall(user: User, doc: DesignDocument, rev: DesignDocumentRevision) -> Denied | None:
    if rev.status not in ("in_review", "in_approval"):
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)} — only a revision that's in review or awaiting approval can be recalled.")
    if not (_is_doc_manager(user, doc) or user.id == rev.created_by_id):
        return Denied(403, f"Only the author of {ref(doc, rev)}, the document owner, or an admin can recall it.")
    return None


def check_review(user: User, doc: DesignDocument, rev: DesignDocumentRevision, reviewer: User | None) -> Denied | None:
    if rev.status != "in_review":
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)}, not in review — there's nothing to check right now.")
    if user.id == rev.created_by_id:
        return Denied(403, f"You wrote {ref(doc, rev)}, so you can't check it yourself — {user_name(reviewer) or 'the named checker'} must.")
    if user.id == rev.approver_id:
        return Denied(403, f"You're the named approver of {ref(doc, rev)}, so checking it too would put both signatures under one name — {user_name(reviewer) or 'the named checker'} must check it.")
    if user.id != rev.reviewer_id:
        return Denied(403, f"{ref(doc, rev)} is with {user_name(reviewer) or 'its named checker'} for checking — only they can pass or return it. "
                           "If they are away, an admin can reassign the approval in My Approvals.")
    return None


def check_approve(user: User, doc: DesignDocument, rev: DesignDocumentRevision, approver: User | None) -> Denied | None:
    if rev.status != "in_approval":
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)}, not awaiting approval — there's nothing to approve right now.")
    if user.id == rev.created_by_id:
        return Denied(403, f"You wrote {ref(doc, rev)}, so you can't approve it yourself — {user_name(approver) or 'the named approver'} must.")
    if user.id == rev.reviewed_by_id:
        return Denied(403, f"You checked {ref(doc, rev)}, so the approval has to come from someone else — {user_name(approver) or 'the named approver'}.")
    if user.id != rev.approver_id:
        return Denied(403, f"{ref(doc, rev)} is waiting on {user_name(approver) or 'its named approver'} — only they can approve or return it. "
                           "If they are away, an admin can reassign the approval in My Approvals.")
    return None


def check_new_revision(user: User, doc: DesignDocument) -> Denied | None:
    if doc.status == "obsolete":
        return Denied(409, f"{doc.doc_number} is obsolete — an admin must reactivate it before it can be revised.")
    current = open_revision(doc)
    if current:
        return Denied(409, f"{ref(doc, current)} is already open ({REVISION_STATUS_PHRASE.get(current.status, current.status)}). Finish or discard it before starting another revision.")
    latest = latest_revision(doc)
    if not released_revision(doc) and not (latest and latest.status == "customer_rejected"):
        return Denied(409, f"{doc.doc_number} has no released revision yet — a new revision can only be started from a released one (or one the customer rejected).")
    return None


def check_release(user: User, doc: DesignDocument, rev: DesignDocumentRevision, can_release: bool) -> Denied | None:
    """Releasing a revision that stopped at `approved` because the customer
    must approve it first. `can_release`: the user is the Design head, the
    revision's approver (resolved by the caller; an admin is not enough)."""
    if rev.status != "approved":
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)} — only an approved revision waiting on the customer can be released here.")
    if not can_release:
        return Denied(403, f"Only the Design head or the approver of {ref(doc, rev)} can release it — being an admin is not enough. "
                           "Ask the Design head (or set one in Design › Settings) to release it.")
    return None


def check_discard_revision(user: User, doc: DesignDocument, rev: DesignDocumentRevision) -> Denied | None:
    if rev.status != "draft":
        return Denied(409, f"{ref(doc, rev)} is {REVISION_STATUS_PHRASE.get(rev.status, rev.status)} — only a draft revision can be discarded. Recall it first if it's in review.")
    # A later revision can be discarded when an earlier one was released —
    # or rejected by the customer (otherwise R1 drafted after a customer
    # rejection of R0 could be neither discarded nor deleted).
    earlier = any(
        r.revision_index < rev.revision_index and r.status in ("released", "superseded", "customer_rejected")
        for r in live_revisions(doc)
    )
    if rev.revision_index == 0 or not earlier:
        return Denied(409, f"{ref(doc, rev)} is the document's first revision — delete the document instead of discarding it.")
    if not (_is_doc_manager(user, doc) or user.id == rev.created_by_id):
        return Denied(403, f"Only the author of {ref(doc, rev)}, the document owner, or an admin can discard it.")
    return None


def check_obsolete(user: User, doc: DesignDocument) -> Denied | None:
    if doc.status == "obsolete":
        return Denied(409, f"{doc.doc_number} is already obsolete.")
    if not ever_released(doc) and not any(r.status == "customer_rejected" for r in live_revisions(doc)):
        return Denied(409, f"{doc.doc_number} was never released, so there's nothing to withdraw from use — delete it instead.")
    current = open_revision(doc)
    if current:
        return Denied(409, f"{ref(doc, current)} is still open ({REVISION_STATUS_PHRASE.get(current.status, current.status)}). Recall and discard it before marking the document obsolete.")
    if not (is_admin(user) or user.id == doc.owner_id):
        return Denied(403, f"Only the owner of {doc.doc_number} or an admin can mark it obsolete.")
    return None


def check_reactivate(user: User, doc: DesignDocument) -> Denied | None:
    if doc.status != "obsolete":
        return Denied(409, f"{doc.doc_number} isn't obsolete — there's nothing to reactivate.")
    if not is_admin(user):
        return Denied(403, f"Only an admin can reactivate an obsolete document ({doc.doc_number}).")
    return None


def check_delete_document(user: User, doc: DesignDocument) -> Denied | None:
    if ever_released(doc):
        return Denied(409, f"{doc.doc_number} has been released, so it's a controlled record and can't be deleted. Mark it obsolete instead.")
    if any(r.status in ("approved", "customer_rejected") for r in live_revisions(doc)):
        return Denied(409, f"{doc.doc_number} has been approved and sent towards the customer, so it's kept on record. Mark it obsolete instead.")
    current = open_revision(doc)
    if current and current.status != "draft":
        return Denied(409, f"{ref(doc, current)} is {REVISION_STATUS_PHRASE.get(current.status, current.status)}. Recall it to draft before deleting the document.")
    if not _is_doc_manager(user, doc):
        return Denied(403, f"Only the owner of {doc.doc_number}, the person who created it, or an admin can delete it.")
    return None


def allowed_document_actions(user: User, doc: DesignDocument, *, viewer: bool = False, head: bool = False) -> list[str]:
    """What the detail page may offer `user` right now. Revision-level
    actions refer to the open revision. A viewer (not on the Design team)
    may only comment and raise an ECR."""
    actions: list[str] = ["comment", "raise_ecr"]
    if viewer:
        return actions
    if not check_edit_document(user, doc):
        actions.append("edit")
    if not check_new_revision(user, doc):
        actions.append("new_revision")
    if not check_obsolete(user, doc):
        actions.append("obsolete")
    if not check_reactivate(user, doc):
        actions.append("reactivate")
    if not check_delete_document(user, doc) and may_delete(user, doc, "documents"):
        actions.append("delete")
    current = open_revision(doc)
    if current:
        if not check_manage_draft(user, doc, current):
            actions += ["edit_revision", "manage_files", "submit"]
        if not check_discard_revision(user, doc, current) and may_delete(user, current, "documents"):
            actions.append("discard_revision")
        if not check_recall(user, doc, current):
            actions.append("recall")
        if current.status == "in_review" and not check_review(user, doc, current, None):
            actions.append("review")
        if current.status == "in_approval" and not check_approve(user, doc, current, None):
            actions.append("approve")
        if current.status == "approved" and not check_release(user, doc, current, head or user.id == current.approver_id):
            actions.append("release")
    return actions


# ---------------------------------------------------------------------------
# ECN rules
# ---------------------------------------------------------------------------

def _phrase(ecn: DesignChangeNotice) -> str:
    return ECN_STATUS_PHRASE.get(ecn.status, ecn.status)


def check_ecn_edit(user: User, ecn: DesignChangeNotice) -> Denied | None:
    if ecn.status != "draft":
        return Denied(409, f"{ecn.ecn_number} is {_phrase(ecn)}, so it can no longer be edited.")
    if not (is_admin(user) or user.id == ecn.created_by_id):
        return Denied(403, f"Only the person who raised {ecn.ecn_number} or an admin can edit it.")
    return None


def check_ecn_decide(user: User, ecn: DesignChangeNotice, approver: User | None) -> Denied | None:
    if ecn.status != "submitted":
        return Denied(409, f"{ecn.ecn_number} is {_phrase(ecn)}, not awaiting approval.")
    if user.id == ecn.created_by_id:
        return Denied(403, f"You raised {ecn.ecn_number}, so you can't approve or reject it — {user_name(approver) or 'the named approver'} must.")
    if user.id != ecn.approver_id:
        return Denied(403, f"{ecn.ecn_number} is waiting on {user_name(approver) or 'its named approver'} — only they can decide it. "
                           "If they are away, an admin can reassign the approval in My Approvals.")
    return None


def check_ecn_implement(
    user: User, ecn: DesignChangeNotice, *, raiser_id: int | None = None, head_for_decision: bool = False,
) -> Denied | None:
    """Four-eyes on "implemented": whoever created the ECN or raised the ECR it came from can never confirm it.
    The ECN's approver or another Design head (a real head on the team: `head_for_decision`, never an admin just
    by being admin) can. `raiser_id`: the source ECR's raiser, resolved by the caller."""
    if ecn.status != "approved":
        return Denied(409, f"{ecn.ecn_number} is {_phrase(ecn)} — only an approved ECN can be marked implemented.")
    if user.id == ecn.created_by_id or (raiser_id is not None and user.id == raiser_id):
        return Denied(403, "You raised this change, so someone else must confirm it is implemented - ask another Design head.")
    if not (head_for_decision or user.id == ecn.approver_id):
        return Denied(403, f"Only {ecn.ecn_number}'s approver or another Design head (not the person who raised it) can mark it "
                           "implemented. An admin is not an approver: ask a Design head named in Design > Settings.")
    return None


def check_ecn_cancel(
    user: User, ecn: DesignChangeNotice, *, head: bool = False, released_refs=(), in_flight_refs=(),
) -> Denied | None:
    """Draft/submitted ECNs can always be cancelled. An approved ECN can be
    cancelled while nothing raised under it is released yet (e.g. an affected
    drawing went obsolete, so it could never be implemented). `head`: the user
    is the Design head; `released_refs`: revisions under this ECN already
    released; `in_flight_refs`: revisions under it still moving through
    check/approval/customer approval (both resolved by the caller) — those
    must be recalled or settled first, or they could release under a
    cancelled ECN."""
    if ecn.status not in ("draft", "submitted", "approved"):
        return Denied(409, f"{ecn.ecn_number} is {_phrase(ecn)} — only a draft, submitted or approved (not yet released) ECN can be cancelled.")
    if ecn.status == "approved" and released_refs:
        return Denied(
            409,
            f"{ecn.ecn_number} can't be cancelled — {', '.join(released_refs)} is already released under it. "
            "Finish the remaining revisions and mark the ECN implemented, or raise a new ECR to reverse the change.",
        )
    if ecn.status == "approved" and in_flight_refs:
        return Denied(
            409,
            f"{ecn.ecn_number} can't be cancelled yet — {'; '.join(in_flight_refs)} under it. "
            "Recall revisions that are in review or awaiting approval back to draft; for a drawing waiting on the customer, "
            "record the customer's response on its submission first. Then cancel the ECN.",
        )
    if not (is_admin(user) or head or user.id == ecn.created_by_id):
        return Denied(403, f"Only the person who raised {ecn.ecn_number}, the Design head or an admin can cancel it.")
    return None


def check_ecn_delete(user: User, ecn: DesignChangeNotice) -> Denied | None:
    if ecn.status != "draft":
        return Denied(409, f"{ecn.ecn_number} is {_phrase(ecn)} — only a draft ECN can be deleted. Cancel it instead so the record is kept.")
    if not (is_admin(user) or user.id == ecn.created_by_id):
        return Denied(403, f"Only the person who raised {ecn.ecn_number} or an admin can delete it.")
    return None


def allowed_ecn_actions(
    user: User, ecn: DesignChangeNotice, *, head: bool = False, released_refs=(), in_flight_refs=(),
    raiser_id: int | None = None, head_for_decision: bool = False,
) -> list[str]:
    actions: list[str] = ["comment"]
    if not check_ecn_edit(user, ecn):
        actions += ["edit", "submit"]
    if not check_ecn_decide(user, ecn, None):
        actions += ["approve", "reject"]
    if not check_ecn_implement(user, ecn, raiser_id=raiser_id, head_for_decision=head_for_decision):
        actions.append("implement")
    if not check_ecn_cancel(user, ecn, head=head, released_refs=released_refs, in_flight_refs=in_flight_refs):
        actions.append("cancel")
    if not check_ecn_delete(user, ecn) and may_delete(user, ecn, "change_notices"):
        actions.append("delete")
    return actions
