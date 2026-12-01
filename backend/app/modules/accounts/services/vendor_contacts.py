"""A vendor's contact people (owner, 2026-12-01): several people, each with several phones and emails.

Stored on vendors.contacts (JSON). The first contact is the main one and is copied into the old single-value columns
contact_name / contact_phone / contact_email, which RFQ and PO mails, exports, the Excel import and Finance › Vendors
still use - so nothing that reads those columns changes.
"""
from __future__ import annotations

from fastapi import HTTPException

from app.core.validators import EMAIL_RE

MAX_CONTACTS = 20
MAX_VALUES = 10  # phones / emails per contact
_NAME_LEN, _PHONE_LEN, _EMAIL_LEN, _DESIG_LEN = 150, 30, 150, 100


def _values(raw, label: str, who: str, max_len: int) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise HTTPException(status_code=422, detail=f"{who}: {label} must be a list.")
    out: list[str] = []
    for v in raw:
        v = str(v or "").strip()
        if not v or v in out:
            continue
        if len(v) > max_len:
            raise HTTPException(status_code=422, detail=f"{who}: {label} '{v[:40]}…' is longer than {max_len} characters - shorten it.")
        out.append(v)
    if len(out) > MAX_VALUES:
        raise HTTPException(status_code=422, detail=f"{who}: at most {MAX_VALUES} {label}s per contact - remove the extra ones.")
    return out


def clean_contacts(raw) -> list[dict]:
    """Trimmed contacts with blank rows dropped; 422 with the contact, the reason and the fix on bad input."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise HTTPException(status_code=422, detail="Contacts must be a list of contact people.")
    out: list[dict] = []
    for i, c in enumerate(raw, start=1):
        if not isinstance(c, dict):
            raise HTTPException(status_code=422, detail=f"Contact {i} is not valid - fill its name, phones and emails again.")
        name = str(c.get("name") or "").strip()
        who = f"Contact {i}" + (f" ({name})" if name else "")
        designation = str(c.get("designation") or "").strip()
        phones = _values(c.get("phones"), "phone number", who, _PHONE_LEN)
        emails = _values(c.get("emails"), "email", who, _EMAIL_LEN)
        if not (name or designation or phones or emails):
            continue  # an empty row the user added and left blank
        if len(name) > _NAME_LEN:
            raise HTTPException(status_code=422, detail=f"{who}: the name is longer than {_NAME_LEN} characters - shorten it.")
        if len(designation) > _DESIG_LEN:
            raise HTTPException(status_code=422, detail=f"{who}: the designation is longer than {_DESIG_LEN} characters - shorten it.")
        bad = next((e for e in emails if not EMAIL_RE.match(e)), None)
        if bad:
            raise HTTPException(status_code=422, detail=f"{who}: '{bad}' is not a valid email address - correct it (name@company.com) or remove it.")
        if not name and not (phones or emails):
            continue
        if not name:
            raise HTTPException(status_code=422, detail=f"{who}: type the contact person's name, or remove this contact.")
        out.append({"name": name, "designation": designation or None, "phones": phones, "emails": emails})
    if len(out) > MAX_CONTACTS:
        raise HTTPException(status_code=422, detail=f"A vendor can have at most {MAX_CONTACTS} contact people - remove the extra ones.")
    return out


def apply_contacts(data: dict) -> None:
    """Payload with "contacts": clean them and copy the main (first) contact into the single-value columns."""
    if "contacts" not in data:
        return
    contacts = clean_contacts(data["contacts"])
    data["contacts"] = contacts or None
    main = contacts[0] if contacts else {}
    data["contact_name"] = main.get("name") or None
    data["contact_phone"] = (main.get("phones") or [None])[0]
    data["contact_email"] = (main.get("emails") or [None])[0]


def contacts_of(v) -> list[dict]:
    """The vendor's contacts; a vendor saved before the field shows its single contact as one entry."""
    if v.contacts:
        return v.contacts
    if v.contact_name or v.contact_phone or v.contact_email:
        return [{"name": v.contact_name or "", "designation": None,
                 "phones": [v.contact_phone] if v.contact_phone else [], "emails": [v.contact_email] if v.contact_email else []}]
    return []


def _main_first(values: list[str], main: str | None) -> list[str]:
    """The main value replaces the first one; the rest stay (without a duplicate of the main value)."""
    rest = [x for x in values[1:] if x != main]
    return ([main] if main else []) + rest


def main_contact_changed_alone(v) -> None:
    """contact_* were edited where only the single values are shown (Finance › Vendors, import): put them in the
    first contact, keeping that contact's other phones / emails and the other contacts."""
    if not v.contacts:
        return
    first = dict(v.contacts[0])
    first["name"] = v.contact_name or first.get("name") or ""
    first["phones"] = _main_first(first.get("phones") or [], v.contact_phone)
    first["emails"] = _main_first(first.get("emails") or [], v.contact_email)
    v.contacts = [first, *v.contacts[1:]]
