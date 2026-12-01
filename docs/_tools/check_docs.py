"""Documentation checker: headers, links, secrets, wording.

    python docs/_tools/check_docs.py [--strict]

Exit code 1 if a possible secret is found, or (with --strict) if any problem is found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docs_common import CONTROLLED, DOCS, iter_docs, parse_front_matter

REQUIRED = ["doc_id", "title", "category", "status", "version", "owner", "audience", "last_verified", "review_cycle", "source_commit", "sources"]
STATUSES = {"Draft", "Reviewed", "Current"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SECRET_RES = [
    (re.compile(r"://[^\s/:@]{2,}:[^\s@/]{3,}@"), "connection string with credentials"),
    (re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}"), "JWT-like token"),
    (re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"), "private key"),
    (re.compile(r"(?i)(account ?key|client_secret|secret_key|api[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9+/_\-]{16,}"), "secret assignment"),
    (re.compile(r"(?<![\d.])(?!127\.0\.0\.1|0\.0\.0\.0|1\.0\.0\.0)(?:\d{1,3}\.){3}\d{1,3}(?![\d.])"), "IP address"),
]
SAP_RE = re.compile(r"\bSAP\b|\b(ME21N|ME22N|MIGO|MIRO|ME5A|MB1A|MB51|F-\d\d|FB\d\d|XK0\d)\b|info record", re.I)
HINGLISH_RE = re.compile(r"\b(hai|hain|nahi|nahin|kya|kaise|kyu|kyun|karo|karna|kare|kijiye|aap|apka|apko|abhi|bhi|yeh|woh|aur|lekin|matlab|sab|kuch|haan|theek|sahi|galat|chahiye|dekho|banao|jaisa|isliye)\b", re.I)
USER_FACING =("05-manuals", "00-start")
# ADRs carry their own status line (template.md) and are never rewritten: no YAML header required.
NO_HEADER_REQUIRED = ("06-decisions",)
PLACEHOLDER_PASS = re.compile(r"^(pass|password|passwd|pwd|secret|changeme|change-me|xxx+|\*+|your.*|<.*|\{.*|\$.*|example.*|redacted|secret_here)$", re.I)
CONN_RE = re.compile(r"://([^\s/:@]{2,}):([^\s@/]{3,})@")
FORBIDDEN_CONTEXT = re.compile(r"never appear|forbidden|do not use|don't use|avoid|must not|not allowed|banned", re.I)


def main() -> int:
    strict = "--strict" in sys.argv
    missing_header, bad_fields, broken, secrets, sap, lang = [], [], [], [], [], []
    for p, rel in iter_docs(include_reference=True):
        text = p.read_text(encoding="utf-8", errors="ignore")
        top = rel.split("/")[0]
        meta, body = parse_front_matter(text)
        generated = top == "03-reference"
        if top in CONTROLLED and not generated and top not in NO_HEADER_REQUIRED:
            if not meta:
                missing_header.append(rel)
            else:
                miss = [k for k in REQUIRED if not meta.get(k)]
                if miss:
                    bad_fields.append((rel, miss))
                elif meta.get("status") not in STATUSES:
                    bad_fields.append((rel, ["status must be Draft, Reviewed or Current"]))
        for m in LINK_RE.finditer(text):
            tgt = m.group(1).split("#")[0]
            if not tgt or re.match(r"^(https?:|mailto:|tel:)", tgt):
                continue
            if not (p.parent / tgt).resolve().exists():
                broken.append((rel, tgt))
        for rx, label in SECRET_RES:
            for m in rx.finditer(text):
                snippet = m.group(0)
                if label.startswith("connection string"):
                    cm = CONN_RE.search(snippet)
                    if cm and PLACEHOLDER_PASS.match(cm.group(2)):
                        continue  # documented placeholder, not a credential
                secrets.append((rel, label, snippet[:6] + "…"))
        if top in CONTROLLED and not generated and HINGLISH_RE.search(body):
            lang.append(rel)
        if top in USER_FACING:
            for line in text.splitlines():
                if SAP_RE.search(line) and not FORBIDDEN_CONTEXT.search(line):
                    sap.append(rel)
                    break
    print(f"checked documents; header missing: {len(missing_header)}; incomplete headers: {len(bad_fields)}; "
          f"broken links: {len(broken)}; possible secrets/addresses: {len(secrets)}; SAP wording in user-facing docs: {len(sap)}")
    for rel in missing_header[:40]:
        print("  [header missing]", rel)
    for rel, miss in bad_fields[:40]:
        print("  [header incomplete]", rel, "missing:", ",".join(miss))
    for rel, tgt in broken[:60]:
        print("  [broken link]", rel, "->", tgt)
    for rel, label, snip in secrets[:40]:
        print("  [SECRET?]", rel, label, snip)
    for rel in sap[:20]:
        print("  [SAP wording]", rel)
    for rel in lang[:40]:
        print("  [not professional English (Hindi/Hinglish words)]", rel)
    if secrets:
        return 1
    return 1 if strict and (missing_header or bad_fields or broken or sap or lang) else 0


if __name__ == "__main__":
    raise SystemExit(main())
