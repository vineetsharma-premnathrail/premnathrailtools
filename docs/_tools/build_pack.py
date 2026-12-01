"""Builds the distributable PDF documentation pack (Markdown stays the source of truth).

    python docs/_tools/build_pack.py [--with-reference] [--only 04-security]

Output: docs/_build/pdf/<folder>.pdf per documentation folder and one combined
Premnathrail_Portal_Documentation_<date>.pdf with bookmarks. Needs: mistune, PyMuPDF (fitz) and Google Chrome.
Mermaid diagrams are rendered when the machine is online (cdnjs); offline they show as code blocks.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

import mistune

from docs_common import CONTROLLED, DOCS, iter_docs, parse_front_matter, today

CHROME_CANDIDATES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                     "/usr/bin/google-chrome", "/usr/bin/chromium"]
OUT = DOCS / "_build" / "pdf"
TITLES = {"00-start": "Start here", "01-system": "System: overview, architecture, security, integration", "02-modules": "Module documentation",
          "03-reference": "Generated reference", "04-operations": "Operations: deployment, backup, troubleshooting", "05-manuals": "User and administrator manuals",
          "06-decisions": "Decisions"}
ORDER = ["00-start", "01-system", "02-modules", "04-operations", "05-manuals", "06-decisions", "03-reference"]

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm; @bottom-center { content: counter(page); font-size: 8pt; color:#666 } @bottom-left { content: "Premnathrail Portal documentation"; font-size:8pt; color:#666 } }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.4pt; line-height: 1.4; color:#1b1f24; }
h1 { font-size: 20pt; color:#14213d; border-bottom: 2px solid #14213d; padding-bottom:4px; margin:0 0 8px; }
h2 { font-size: 13.5pt; color:#14213d; margin:16px 0 6px; page-break-after:avoid; } h3 { font-size:11pt; color:#14213d; margin:12px 0 4px; page-break-after:avoid; }
table { border-collapse:collapse; width:100%; margin:6px 0 10px; font-size:8.4pt; } tr { page-break-inside:avoid; }
th { background:#14213d; color:#fff; text-align:left; padding:3px 5px; } td { border:1px solid #cfd6df; padding:3px 5px; vertical-align:top; word-break:break-word; }
tr:nth-child(even) td { background:#f5f7fa; }
code { font-family: Consolas, monospace; font-size:8.4pt; background:#eef1f5; padding:0 2px; border-radius:3px; }
pre { background:#f1f3f6; border:1px solid #d9dee6; padding:5px 7px; white-space:pre-wrap; word-break:break-word; font-size:8pt; page-break-inside:avoid; }
pre code { background:none; padding:0; } blockquote { margin:6px 0; padding:4px 10px; border-left:4px solid #c0392b; background:#fdf1ef; }
.doc { page-break-before: always; } .doc:first-of-type { page-break-before: auto; }
.control { font-size:8pt; color:#444; margin:0 0 10px; } .control td, .control th { padding:2px 5px; }
.cover { text-align:center; padding-top:70mm; page-break-after: always; } .cover h1 { border:none; font-size:30pt; }
.cover .sub { font-size:14pt; color:#444; margin-top:6px; } .cover .meta { margin-top:30px; color:#666; font-size:10pt; }
.nw { white-space:nowrap; } .toc li { margin:2px 0; } pre.mermaid { background:#fff; border:none; text-align:center; }
"""


def chrome() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    raise SystemExit("Chrome or Edge not found; set CHROME_CANDIDATES in build_pack.py")


MD = mistune.create_markdown(plugins=["table"], escape=False, hard_wrap=False)


def render_doc(text: str, rel: str) -> tuple[str, str, dict]:
    meta, body = parse_front_matter(text)
    body = re.sub(r"```mermaid\n(.*?)```", lambda m: "\n<pre class=\"mermaid\">" + html.escape(m.group(1)) + "</pre>\n", body, flags=re.S)
    body = re.sub(r"\]\(([^)#\s]+?)\.md(#[^)]*)?\)", lambda m: "](#" + re.sub(r"[^a-z0-9]+", "-", m.group(1).lower()).strip("-") + ")", body)
    title = meta.get("title") or next((l[2:].strip() for l in body.splitlines() if l.startswith("# ")), rel)
    ctrl = ""
    if meta:
        cells = [("Document id", "doc_id"), ("Version", "version"), ("Status", "status"), ("Owner", "owner"), ("Last verified", "last_verified"), ("Review", "review_cycle")]
        ctrl = "<table class='control'><tr>" + "".join(f"<th>{a}</th>" for a, _ in cells) + "</tr><tr>" + "".join(f"<td>{html.escape(meta.get(k, '-'))}</td>" for _, k in cells) + "</tr></table>"
    rendered = MD(body)
    rendered = re.sub(r"<td>([^<\s]{1,16})</td>", lambda m: "<td class='nw'>" + m.group(1) + "</td>", rendered)  # keep ids and short words on one line
    if rendered.lstrip().startswith("<h1>"):
        end = rendered.index("</h1>") + 5
        rendered = rendered[:end] + ctrl + rendered[end:]
    else:
        rendered = ctrl + rendered
    return title, rendered, meta


def page(title: str, inner: str) -> str:
    return ("<!doctype html><html><head><meta charset='utf-8'><title>" + html.escape(title) + "</title><style>" + CSS + "</style>"
            "<script src='https://cdnjs.cloudflare.com/ajax/libs/mermaid/10.9.1/mermaid.min.js'></script>"
            "<script>window.addEventListener('load',function(){try{mermaid.initialize({startOnLoad:false,securityLevel:'strict'});mermaid.run({querySelector:'pre.mermaid'});}catch(e){}});</script>"
            "</head><body>" + inner + "</body></html>")


def to_pdf(html_text: str, name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    h = OUT / (name + ".html")
    h.write_text(html_text, encoding="utf-8")
    pdf = OUT / (name + ".pdf")
    subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=20000",
                    f"--print-to-pdf={pdf}", h.as_uri()], check=True, timeout=300, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    h.unlink(missing_ok=True)
    return pdf


def main() -> None:
    with_ref = "--with-reference" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    folders: "OrderedDict[str, list[tuple[str, str, str]]]" = OrderedDict((f, []) for f in ORDER)
    for p, rel in iter_docs(include_reference=with_ref):
        top = rel.split("/")[0]
        if top.endswith(".md") or top not in folders:
            continue
        if rel.startswith("releases/weekly/"):
            continue
        if only and top != only:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        meta, _ = parse_front_matter(text)
        if meta.get("status") == "Deprecated":
            continue
        title, rendered, meta = render_doc(text, rel)
        anchor = re.sub(r"[^a-z0-9]+", "-", rel[:-3].lower()).strip("-")
        folders[top].append((rel, title, f"<section class='doc' id='{anchor}'>{rendered}</section>"))
    built = []
    for top, docs in folders.items():
        if not docs or (top == "03-reference" and not with_ref):
            continue
        toc = "".join(f"<li>{html.escape(t)}</li>" for _, t, _ in docs)
        cover = (f"<div class='cover'><h1>{html.escape(TITLES.get(top, top))}</h1><div class='sub'>Premnathrail Portal</div>"
                 f"<div class='meta'>{len(docs)} documents · {today().isoformat()}</div></div><h2>Contents</h2><ol class='toc'>{toc}</ol>")
        pdf = to_pdf(page(TITLES.get(top, top), cover + "".join(h for _, _, h in docs)), top)
        built.append((top, pdf, [t for _, t, _ in docs]))
        print("built", pdf.name, len(docs), "documents")
    if only or not built:
        return
    import fitz
    main_cover = to_pdf(page("Premnathrail Portal documentation", "<div class='cover'><h1>Premnathrail Portal</h1><div class='sub'>Complete system documentation</div>"
                             f"<div class='meta'>Version date {today().isoformat()} · updated every Friday<br>Controlled by ERP-GOV-001 (Document control)</div></div>"), "_cover")
    out = fitz.open()
    toc = []
    out.insert_pdf(fitz.open(main_cover))
    for top, pdf, titles in built:
        start = len(out) + 1
        toc.append([1, TITLES.get(top, top), start])
        out.insert_pdf(fitz.open(pdf))
    out.set_toc(toc)
    final = OUT / f"Premnathrail_Portal_Documentation_{today().isoformat()}.pdf"
    out.save(final, deflate=True)
    main_cover.unlink(missing_ok=True)
    print("combined:", final.name, len(out), "pages")


if __name__ == "__main__":
    main()
