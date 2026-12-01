import re
from datetime import date, datetime
from html import escape
from html.parser import HTMLParser
from typing import Annotated
from urllib.parse import urlparse

from pydantic import AfterValidator, BaseModel

# Follow-up Observation / Action plan come from the rich-text editor and are shown with
# dangerouslySetInnerHTML, so the HTML is cleaned on the way in (stored XSS, review INP-1).
# Allowed = what the editor makes (RichTextEditor.tsx ALLOWED_TAGS) + underline and links;
# every attribute is dropped except a span's font-size in px and a link's http(s)/mailto/tel href.
_RT_TAGS = {"b": "b", "strong": "strong", "i": "i", "em": "em", "u": "u", "ul": "ul", "ol": "ol", "li": "li", "p": "p", "div": "div",
            "span": "span", "a": "a", "h1": "h1", "h2": "h2", "h3": "h3", "h4": "h4", "h5": "h5", "h6": "h6"}
_RT_DROP_CONTENT = {"script", "style", "head", "title", "iframe", "object", "embed", "noscript", "template", "svg", "math", "textarea", "select", "option"}
_RT_FONT_SIZE = re.compile(r"(?:^|;)\s*font-size\s*:\s*(\d{1,2}px)\s*(?:;|$)", re.I)
_RT_SAFE_SCHEMES = {"http", "https", "mailto", "tel"}


class _RichTextCleaner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in _RT_DROP_CONTENT:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "br":
            self.out.append("<br>")
            return
        name = _RT_TAGS.get(tag)
        if name is None:
            return
        extra = ""
        attrs = dict(attrs)
        if name == "span":
            m = _RT_FONT_SIZE.search(attrs.get("style") or "")
            if m:
                extra = f' style="font-size:{m.group(1)}"'
        elif name == "a":
            href = (attrs.get("href") or "").strip()
            if urlparse(href).scheme.lower() in _RT_SAFE_SCHEMES:
                extra = f' href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer"'
        self.out.append(f"<{name}{extra}>")
        self.stack.append(name)

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and not self.skip:
            self.out.append("<br>")

    def handle_endtag(self, tag):
        if tag in _RT_DROP_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        name = _RT_TAGS.get(tag)
        if self.skip or name is None or name not in self.stack:
            return
        while self.stack:  # closing a tag also closes whatever was opened inside it
            top = self.stack.pop()
            self.out.append(f"</{top}>")
            if top == name:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(escape(data, quote=False))

    def result(self) -> str:
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        return "".join(self.out)


def clean_rich_text(value: str | None) -> str | None:
    """Editor HTML with scripts, event handlers, unknown tags and unsafe links removed; formatting kept."""
    if not value:
        return value
    cleaner = _RichTextCleaner()
    cleaner.feed(value)
    cleaner.close()
    return cleaner.result().strip()


RichText = Annotated[str | None, AfterValidator(clean_rich_text)]


class ActivityAttachmentResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    activity_id: int
    filename: str
    content_type: str | None = None
    size: int | None = None
    sharepoint_path: str | None = None
    sharepoint_url: str | None = None
    created_at: datetime | None = None


class ActivityContactDetail(BaseModel):
    name: str
    designation: str | None = None
    mobile: str | None = None
    email: str | None = None


class MomItem(BaseModel):
    observation: str | None = None
    action_plan: str | None = None
    responsibility: str | None = None
    # Free text (not a strict date) — typed as its own numbered-list point,
    # same as observation/action_plan, so it isn't tied to a single date-picker.
    target_date: str | None = None


class ActivityCreate(BaseModel):
    activity_type: str | None = None
    subject: str | None = None
    org_id: int | None = None
    org_contact_id: int | None = None
    contact_ids: list[int] | None = None
    related_module: str | None = None
    related_id: int | None = None
    universal_id: str | None = None
    activity_date: date | None = None
    next_followup: date | None = None
    assigned_to: str | None = None
    status: str = "Open"
    remarks: RichText = None
    action_plan: RichText = None
    mom_items: list[MomItem] | None = None


class ActivityUpdate(BaseModel):
    activity_type: str | None = None
    subject: str | None = None
    org_contact_id: int | None = None
    contact_ids: list[int] | None = None
    activity_date: date | None = None
    next_followup: date | None = None
    assigned_to: str | None = None
    status: str | None = None
    remarks: RichText = None
    action_plan: RichText = None
    mom_items: list[MomItem] | None = None


class ActivityResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    mom_revision: int = 0
    activity_type: str | None = None
    subject: str | None = None
    org_id: int | None = None
    org_contact_id: int | None = None
    contact_ids: list[int] | None = None
    related_module: str | None = None
    related_id: int | None = None
    universal_id: str | None = None
    activity_date: date | None = None
    next_followup: date | None = None
    assigned_to: str | None = None
    assigned_to_id: int | None = None
    status: str
    remarks: str | None = None
    action_plan: str | None = None
    mom_items: list[MomItem] | None = None
    created_by_id: int | None = None
    created_at: datetime | None = None

    # Display-only, filled in by the route (not stored on the Activity row
    # itself) — see `_enrich()` in routes/activities.py.
    contact_names: list[str] = []
    contact_details: list[ActivityContactDetail] = []
    related_label: str | None = None
    created_by_name: str | None = None
    org_name: str | None = None
    attachments: list[ActivityAttachmentResponse] = []


class MomExportRequest(BaseModel):
    subject: str
    meeting_date: date
    pew_member_ids: list[int] = []
    client_contact_ids: list[int] = []
    activity_ids: list[int] = []
