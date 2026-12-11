"""History section of an employee record (owner, 2026-12-04): every change
to the record, oldest change last.

Built from the audit trail that already exists — nothing new is written:
  * the employee profile itself (registered in core/audit_registry.py, so
    every save, lifecycle completion and import is logged automatically);
  * the lifecycle events of this person (joining / confirmation / transfer /
    promotion / exit);
  * their documents (upload / verify / replace / delete).

The raw audit rows carry column keys and ids (``department_id 3 → 5``); this
turns them into readable lines (``Department: Design → Production``).
Sections the viewer may not see (personal details, statutory IDs, HR remarks)
are left out of the history too, exactly as they are blanked on the record."""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.modules.hr.models.employee_profile import HrEmployeeProfile
from app.modules.hr.models.lifecycle import HrLifecycleEvent
from app.modules.hr.models.masters import HrDesignation, HrGrade, HrShift, HrWorkSite
from app.modules.hr.services.calendar import IST
from app.modules.hr.services.workforce_rules import FIELDS
from app.modules.main.models.audit_log import AuditLog
from app.modules.main.models.user import User
from app.modules.main.models.user_document import UserDocument
from app.modules.organization.models.branch import Branch
from app.modules.organization.models.cost_center import CostCenter
from app.modules.organization.models.department import Department

MAX_ROWS = 500

# Bookkeeping columns that say nothing to a reader. profile_id / event_id point
# at this very record and its event; template / sort order are checklist set-up.
_SKIP = {"id", "created_at", "updated_at", "created_by_id", "updated_by_id", "record_status", "lock_version", "deleted_at",
         "profile_id", "event_id", "template_id", "sort_order", "completion_summary"}

_EXTRA_LABELS = {
    "user_id": "Portal account", "reporting_profile_id": "Supervisor", "work_site_id": "Site",
    "cost_center_id": "Cost centre", "date_of_exit": "Date of exit", "notes": "HR remarks",
    "biometric_code": "Biometric code", "profile_photo_url": "Photo", "portal_role_id": "Portal role",
    "employment_status": "Employment status", "aadhaar_last4": "Aadhaar (last 4)",
    "owner_user_id": "Owner", "done_by_id": "Done by", "done_at": "Done at",
    "completed_by_id": "Completed by", "completed_at": "Completed at", "handover_to_id": "Handover to",
}

# Short codes shown upper-case (checklist categories), not as "It" / "Hr".
_UPPER = {"hr": "HR", "it": "IT", "id": "ID", "pf": "PF", "esi": "ESI"}

_LIFECYCLE_TYPES = {"joining": "Joining", "confirmation": "Confirmation", "transfer": "Transfer", "promotion": "Promotion", "exit": "Exit"}


def _labels() -> dict[str, str]:
    out = {f["key"]: f["label"] for f in FIELDS if f.get("key")}
    out.update({k: v for k, v in _EXTRA_LABELS.items() if k not in out})
    return out


def _pretty_key(key: str) -> str:
    return key.removesuffix("_id").replace("_", " ").capitalize()


def _loads(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        val = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return val if isinstance(val, dict) else {}


# column -> (model, attribute shown)
_REFS: dict[str, tuple[Any, str]] = {
    "department_id": (Department, "name"), "branch_id": (Branch, "name"), "designation_id": (HrDesignation, "name"),
    "grade_id": (HrGrade, "code"), "shift_id": (HrShift, "name"), "work_site_id": (HrWorkSite, "name"),
    "cost_center_id": (CostCenter, "name"), "reporting_manager_id": (User, "name"), "user_id": (User, "name"),
    # lifecycle event targets
    "to_department_id": (Department, "name"), "to_branch_id": (Branch, "name"), "to_designation_id": (HrDesignation, "name"),
    "to_grade_id": (HrGrade, "code"), "to_manager_id": (User, "name"),
    "from_department_id": (Department, "name"), "from_branch_id": (Branch, "name"), "from_designation_id": (HrDesignation, "name"),
    "from_grade_id": (HrGrade, "code"), "from_manager_id": (User, "name"), "handover_to_id": (User, "name"),
    # people on lifecycle events and checklist steps
    "completed_by_id": (User, "name"), "done_by_id": (User, "name"), "owner_user_id": (User, "name"),
}


class _Names:
    """Resolves ids to names, one query per (model, id set)."""

    def __init__(self, db: Session):
        self.db = db
        self.cache: dict[tuple[Any, int], str] = {}

    def load(self, wanted: dict[Any, set[int]]) -> None:
        for model, ids in wanted.items():
            ids = {i for i in ids if (model, i) not in self.cache}
            if not ids:
                continue
            for row in self.db.query(model).filter(model.id.in_(ids)).all():
                attr = next((a for a in ("name", "code", "email") if getattr(row, a, None)), None)
                self.cache[(model, row.id)] = str(getattr(row, attr)) if attr else f"#{row.id}"

    def get(self, model: Any, i: Any) -> str:
        try:
            return self.cache.get((model, int(i)), f"#{i}")
        except (TypeError, ValueError):
            return str(i)


def _profile_names(db: Session, ids: set[int]) -> dict[int, str]:
    if not ids:
        return {}
    out: dict[int, str] = {}
    for p in db.query(HrEmployeeProfile).filter(HrEmployeeProfile.id.in_(ids)).all():
        name = " ".join(x for x in (getattr(p, "first_name", None), getattr(p, "middle_name", None), getattr(p, "last_name", None)) if x)
        out[p.id] = name or p.employee_code or f"#{p.id}"
    return out


def _fmt(value: Any) -> str:
    if value in (None, "", [], {}):
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, list):
        return f"{len(value)} entr{'y' if len(value) == 1 else 'ies'}"
    if isinstance(value, dict):
        return "updated"
    text = str(value)
    # ISO dates -> dd/mm/yyyy (the app's date style); times are stored in UTC -> shown in IST
    if len(text) >= 10 and text[4] == "-" and text[7] == "-" and text[:4].isdigit():
        if len(text) > 11 and text[10] in "T ":
            try:
                dt = datetime.fromisoformat(text)
                if dt.tzinfo is not None:
                    dt = dt.astimezone(IST)
                return dt.strftime("%d/%m/%Y %H:%M")
            except ValueError:
                return f"{text[8:10]}/{text[5:7]}/{text[:4]} {text[11:16]}"
        return f"{text[8:10]}/{text[5:7]}/{text[:4]}"
    # stored codes (permanent, on_probation, it) -> "Permanent", "On probation", "IT"
    if text.islower() and "@" not in text and "/" not in text and len(text) < 30:
        if text in _UPPER:
            return _UPPER[text]
        text = text.replace("_", " ")
        text = text[:1].upper() + text[1:]
    return text if len(text) <= 80 else text[:77] + "…"


_ARROW_LINE = re.compile(r"^([^:→]{1,60}):\s*(.*?)\s*→\s*(.*)$")


def _note_line(text: str) -> dict:
    """A completion line ("Department: — → Accounts" or a plain sentence) as a change entry."""
    m = _ARROW_LINE.match(str(text))
    if m:
        return {"field": m.group(1).strip(), "from": m.group(2).strip() or "—", "to": m.group(3).strip() or "—"}
    return {"field": "", "from": "", "to": "", "note": str(text)}


def _item_title(log: AuditLog, old: dict, new: dict) -> str:
    """Checklist step name: from the row values, else from the summary ("Checklist item 'X' added")."""
    title = new.get("title") or old.get("title")
    if not title and log.summary:
        m = re.search(r"'(.+)'", log.summary)
        title = m.group(1) if m else None
    return str(title) if title else "a checklist step"


def employee_history(db: Session, profile: HrEmployeeProfile, hidden_fields: set[str]) -> list[dict]:
    """Newest first. `hidden_fields` = columns the viewer's role blanks."""
    labels = _labels()

    event_ids = [e.id for e in db.query(HrLifecycleEvent.id).filter(
        or_(HrLifecycleEvent.profile_id == profile.id,
            *( [HrLifecycleEvent.user_id == profile.user_id] if profile.user_id else [] ))).all()]
    doc_ids = [d.id for d in db.query(UserDocument.id).filter(
        or_(UserDocument.hr_profile_id == profile.id,
            *( [UserDocument.user_id == profile.user_id] if profile.user_id else [] ))).all()]

    conds = [(AuditLog.entity_type == "hr_employee_profile") & (AuditLog.entity_id == profile.id)]
    if event_ids:
        conds.append((AuditLog.entity_type == "hr_lifecycle_event") & (AuditLog.entity_id.in_(event_ids)))
    if doc_ids:
        conds.append((AuditLog.entity_type == "user_document") & (AuditLog.entity_id.in_(doc_ids)))
    # Deleted documents have no row any more; their delete entry names the owner in old_value.
    owner_marks = [f'"hr_profile_id": {profile.id}']
    if profile.user_id:
        owner_marks.append(f'"user_id": {profile.user_id}')
    for mark in owner_marks:
        for end in (",", "}"):
            conds.append((AuditLog.entity_type == "user_document") & (AuditLog.action == "delete")
                         & AuditLog.old_value.like(f"%{mark}{end}%"))
    logs = (db.query(AuditLog).filter(or_(*conds))
            .order_by(AuditLog.performed_at.desc(), AuditLog.id.desc()).limit(MAX_ROWS).all())

    events = {e.id: e for e in db.query(HrLifecycleEvent).filter(HrLifecycleEvent.id.in_(event_ids)).all()} if event_ids else {}

    # Batch every id we will need to show by name.
    wanted: dict[Any, set[int]] = {}
    profile_ids: set[int] = set()
    actor_ids: set[int] = {log.performed_by_id for log in logs if log.performed_by_id}
    parsed: list[tuple[AuditLog, dict, dict]] = []
    for log in logs:
        old, new = _loads(log.old_value), _loads(log.new_value)
        parsed.append((log, old, new))
        for key in set(old) | set(new):
            for v in (old.get(key), new.get(key)):
                if v in (None, ""):
                    continue
                if key == "reporting_profile_id":
                    try:
                        profile_ids.add(int(v))
                    except (TypeError, ValueError):
                        pass
                elif key in _REFS:
                    try:
                        wanted.setdefault(_REFS[key][0], set()).add(int(v))
                    except (TypeError, ValueError):
                        pass
    if actor_ids:
        wanted.setdefault(User, set()).update(actor_ids)
    names = _Names(db)
    names.load(wanted)
    pnames = _profile_names(db, profile_ids)

    def show(key: str, value: Any) -> str:
        if value in (None, ""):
            return "—"
        if key == "reporting_profile_id":
            try:
                return pnames.get(int(value), f"#{value}")
            except (TypeError, ValueError):
                return str(value)
        if key in _REFS:
            return names.get(_REFS[key][0], value)
        return _fmt(value)

    def field_changes(old: dict, new: dict) -> list[dict]:
        out = []
        for key in new.keys() | old.keys():
            if key in _SKIP or key in hidden_fields:
                continue
            o, n = old.get(key), new.get(key)
            if o == n:
                continue
            out.append({"field": labels.get(key) or _pretty_key(key), "from": show(key, o), "to": show(key, n)})
        out.sort(key=lambda c: c["field"])
        return out

    # Events whose completion has its own "completed" entry (with the list of what
    # changed): their automatic status → completed row would only repeat it.
    completed_logged = {log.entity_id for log, _o, _n in parsed
                        if log.entity_type == "hr_lifecycle_event" and log.action == "completed"}

    rows: list[dict] = []
    for log, old, new in parsed:
        when = log.performed_at.isoformat() if log.performed_at else None
        who = names.get(User, log.performed_by_id) if log.performed_by_id else "System"
        if log.entity_type == "hr_lifecycle_event" and log.action.startswith("checklist_item"):
            ev = events.get(log.entity_id)
            kind = _LIFECYCLE_TYPES.get(ev.event_type, "Lifecycle") if ev else "Lifecycle"
            ref = f" {ev.event_no}" if ev and getattr(ev, "event_no", None) else ""
            step = _item_title(log, old, new)
            verb = log.action.removeprefix("checklist_item_")
            if verb == "added":
                # The checklist is copied in step by step when an event starts:
                # one entry for the whole set, not one per step.
                key = (log.entity_id, when[:19] if when else None, log.performed_by_id)
                prev = rows[-1] if rows else None
                line = {"field": "", "from": "", "to": "", "note": step}
                if prev is not None and prev.get("_group") == key:
                    prev["changes"].insert(0, line)  # newest first in the log -> keep checklist order
                    n = len(prev["changes"])
                    prev["title"] = f"{kind}{ref}: checklist set up ({n} steps)"
                else:
                    rows.append({"id": log.id, "kind": "lifecycle", "title": f"{kind}{ref}: checklist step added",
                                 "changes": [line], "by": who, "at": when, "_group": key})
                continue
            if verb == "removed":
                rows.append({"id": log.id, "kind": "lifecycle", "title": f"{kind}{ref}: step '{step}' removed",
                             "changes": [], "by": who, "at": when})
                continue
            status_changed = "status" in new and new.get("status") != old.get("status")
            # The entry's own time and person already say when / who ticked it.
            drop = {"Status", "Done at", "Done by"} if status_changed else set()
            changes = [c for c in field_changes(old, new) if c["field"] not in drop]
            title = (f"{kind}{ref}: '{step}' marked {_fmt(new.get('status')).lower()}" if status_changed
                     else f"{kind}{ref}: step '{step}' updated")
            if not status_changed and not changes:
                continue
            rows.append({"id": log.id, "kind": "lifecycle", "title": title, "changes": changes, "by": who, "at": when})
            continue
        if log.entity_type == "hr_employee_profile":
            if log.action == "created":
                title, changes = "Employee record created", []
            elif log.action in ("deleted", "soft_deleted"):
                title, changes = "Employee record deleted", []
            else:
                changes = field_changes(old, new)
                if not changes:
                    continue  # only hidden / bookkeeping columns changed
                title = "Record updated"
            rows.append({"id": log.id, "kind": "record", "title": title, "changes": changes, "by": who, "at": when})
        elif log.entity_type == "hr_lifecycle_event":
            ev = events.get(log.entity_id)
            kind = _LIFECYCLE_TYPES.get(ev.event_type, "Lifecycle") if ev else "Lifecycle"
            ref = f" {ev.event_no}" if ev and getattr(ev, "event_no", None) else ""
            if log.action == "created":
                title, changes = f"{kind}{ref} started", []
            elif log.action == "completed":
                # new_value is the completion result: its "changes" lines say what was applied.
                lines = new.get("changes") if isinstance(new.get("changes"), list) else []
                title, changes = f"{kind}{ref} completed", [_note_line(x) for x in lines if x]
            elif "status" in new and new.get("status") != old.get("status"):
                if new.get("status") == "completed" and log.entity_id in completed_logged:
                    continue  # the "completed" entry above carries it, with what changed
                title = f"{kind}{ref} {_fmt(new.get('status')).lower()}"
                drop = {"Status", "Completed at", "Completed by"}
                changes = [c for c in field_changes(old, new) if c["field"] not in drop]
            else:
                changes = field_changes(old, new)
                if not changes and log.action in ("update", "updated"):
                    continue
                title = f"{kind}{ref} {log.action.replace('_', ' ')}" if log.action not in ("update", "updated") else f"{kind}{ref} updated"
            rows.append({"id": log.id, "kind": "lifecycle", "title": title, "changes": changes, "by": who, "at": when})
        else:  # user_document — its summary is already a plain sentence
            title = re.sub(r"\s*\((user|record) #\d+\)$", "", log.summary or f"Document {log.action}")
            rows.append({"id": log.id, "kind": "document", "title": title, "changes": [], "by": who, "at": when})
    for r in rows:
        r.pop("_group", None)
    return rows
