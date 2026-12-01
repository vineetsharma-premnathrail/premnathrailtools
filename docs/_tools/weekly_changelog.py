"""Drafts the weekly change-log entry from Git (read-only).

    python docs/_tools/weekly_changelog.py [--since YYYY-MM-DD]

Writes docs/releases/weekly/<friday>.md as a DRAFT: commits by area, new migrations, the modules touched
(and therefore which module documents to review), and security-relevant commits. A person reviews it and
moves the accepted lines into docs/09-operations/changelog.md.
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict

from docs_common import DOCS, FRONTEND_TO_MODULE, MODULE_DOCS, git, last_friday, today

SEC_WORDS = re.compile(r"\b(auth|permission|scope|security|secret|token|sso|csrf|xss|injection|password|approval|audit)\b", re.I)


def module_for_path(path: str) -> str | None:
    m = re.match(r"backend/app/modules/(\w+)/", path)
    if m:
        return m.group(1)
    m = re.match(r"frontend/src/app/dashboard/([\w-]+)/", path)
    if m:
        return FRONTEND_TO_MODULE.get(m.group(1))
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since")
    args = ap.parse_args()
    since = args.since or last_friday().isoformat()
    out_dir = DOCS / "releases" / "weekly"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw = git("log", f"--since={since} 00:00", "--no-merges", "--date=short", "--pretty=format:@@%h|%ad|%s", "--name-only")
    commits, cur = [], None
    for line in raw.splitlines():
        if line.startswith("@@"):
            h, d, s = line[2:].split("|", 2)
            cur = {"hash": h, "date": d, "subject": s, "files": []}
            commits.append(cur)
        elif line.strip() and cur is not None:
            cur["files"].append(line.strip())

    by_area = defaultdict(list)
    touched = defaultdict(int)
    migrations, security = [], []
    for c in commits:
        prefix = c["subject"].split(":", 1)[0].strip() if ":" in c["subject"] else ""
        area = prefix if 0 < len(prefix) <= 32 and len(prefix.split()) <= 4 else "Other"
        by_area[area].append(c)
        for f in c["files"]:
            m = module_for_path(f)
            if m:
                touched[m] += 1
            if f.startswith("backend/alembic/versions/") and f.endswith(".py"):
                migrations.append((c["hash"], f.rsplit("/", 1)[-1]))
        if SEC_WORDS.search(c["subject"]):
            security.append(c)

    friday = today().isoformat()
    lines = [f"---\ndoc_id: ERP-CHG-W-{friday}\ntitle: Weekly change draft {friday}\ncategory: Change log\nstatus: Draft\nversion: 0.1\n"
             f"owner: Vineet Sharma (Project Lead)\naudience: Project lead, documentation owners\nlast_verified: {friday}\nreview_cycle: Weekly\n---\n",
             f"# Weekly change draft: {friday}\n",
             f"> **DRAFT generated from Git.** Period: commits since {since}. Review, shorten to business words, then move accepted items into "
             "`09-operations/changelog.md`. Do not publish this file as is.\n",
             f"**{len(commits)} commits**, **{len(migrations)} new migration file(s)**, **{len(touched)} module(s) touched**.\n"]

    lines += ["## Modules touched: documents to review\n", "| Code area | Files changed | Review these documents |", "|---|---|---|"]
    for mod, n in sorted(touched.items(), key=lambda x: -x[1]):
        folder = MODULE_DOCS.get(mod, "02-modules/platform")
        lines.append(f"| {mod} | {n} | `docs/{folder}/` (overview, requirements, workflows, io) |")
    if not touched:
        lines.append("| (none) | | |")

    lines += ["\n## New migrations\n"] + ([f"- `{n}` ({h})" for h, n in migrations] or ["- none"])
    lines += ["\n## Changes by area\n"]
    for area, items in sorted(by_area.items(), key=lambda x: (x[0] == "Other", x[0])):
        lines.append(f"### {area} ({len(items)})\n")
        for c in items:
            s = c["subject"]
            s = s if len(s) <= 220 else s[:219] + "…"
            lines.append(f"- {c['date']} `{c['hash']}` {s}")
        lines.append("")
    lines += ["## Security-relevant commits (keyword match, review manually)\n"] + (
        [f"- `{c['hash']}` {c['subject'][:160]}" for c in security] or ["- none"])
    lines += ["\n## Open points\n- verify: wording is business-level and contains no secrets.\n",
              "## Related documents\n- [Change log](../../09-operations/changelog.md) · [Weekly update runbook](../../09-operations/weekly-documentation-update.md)\n"]
    path = out_dir / f"{friday}.md"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"weekly draft: {path.relative_to(DOCS.parent).as_posix()} ({len(commits)} commits since {since})")


if __name__ == "__main__":
    main()
