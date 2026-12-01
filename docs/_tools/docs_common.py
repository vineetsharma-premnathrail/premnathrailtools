"""Shared helpers for the documentation tools (standard library only)."""
from __future__ import annotations

import datetime as dt
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"

# Folders whose documents are controlled (must carry the YAML header from DOCUMENT_CONTROL.md).
CONTROLLED = ["00-start", "01-system", "02-modules", "03-reference", "04-operations", "05-manuals", "06-decisions"]
# Folders that are never indexed or checked as controlled documents.
EXCLUDED_PARTS = {"_old", "11-decisions", "07-deployment", "releases", "agent-runs", "_tools", "_templates", "_build", "erp-review", "module-guides", "videos", "videos_en",
                  "blueprint", "product-data", "user-manuals", "node_modules"}
CYCLE_DAYS = {"weekly": 7, "monthly": 31, "quarterly": 92, "on change": 366}

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def today() -> dt.date:
    return dt.date.today()


def parse_front_matter(text: str) -> tuple[dict, str]:
    m = FM_RE.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, text[m.end():]


def iter_docs(include_reference: bool = False):
    """Yield (path, relative posix path) for Markdown documents that the tools manage."""
    for p in sorted(DOCS.rglob("*.md")):
        rel = p.relative_to(DOCS)
        parts = set(rel.parts)
        if parts & EXCLUDED_PARTS:
            continue
        if rel.parts[0] == "03-reference" and not include_reference:
            continue
        if rel.parts[0] == "old_docs":
            continue
        yield p, rel.as_posix()


def git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        return r.stdout
    except Exception:
        return ""


def last_friday(ref: dt.date | None = None) -> dt.date:
    """The Friday that closed the previous cycle (a week ago if today is Friday)."""
    ref = ref or today()
    delta = (ref.weekday() - 4) % 7
    delta = 7 if delta == 0 else delta
    return ref - dt.timedelta(days=delta)


# Which documentation folder owns which code area (kept in step with AGENT_BRIEF.md).
MODULE_DOCS = {
    "crm": "02-modules/crm", "sales": "02-modules/crm", "products": "02-modules/products", "rnd": "02-modules/rnd",
    "design": "02-modules/design", "electrical": "02-modules/electrical", "hydraulic": "02-modules/hydraulic",
    "p2p": "02-modules/p2p", "store": "02-modules/store", "quality": "02-modules/quality",
    "production": "02-modules/production", "maintenance": "02-modules/maintenance",
    "erp": "02-modules/service-commissioning", "accounts": "02-modules/finance", "hr": "02-modules/hr",
    "projects": "02-modules/projects", "main": "02-modules/platform", "organization": "02-modules/platform",
    "typing_assist": "02-modules/platform",
}
FRONTEND_TO_MODULE = {
    "crm": "crm", "sales": "sales", "products": "products", "rnd": "rnd", "design": "design", "electrical": "electrical",
    "hydraulic": "hydraulic", "p2p": "p2p", "vendors": "p2p", "store": "store", "quality": "quality",
    "production": "production", "maintenance": "maintenance", "erp": "erp", "finance": "accounts", "hr": "hr",
    "pm": "projects", "projects": "projects", "ongoing-projects": "projects", "organization": "organization",
    "users": "main", "approvals": "organization", "admin": "organization",
}
