"""Generates the code-derived reference documentation into docs/03-reference/.

Run with the BACKEND virtualenv python (it imports the app):
    backend/venv/Scripts/python.exe docs/_tools/gen_reference.py

Everything written here is GENERATED. Never edit these files by hand: change the code (or this script)
and regenerate. Each file records the generation date and source commit. Secrets are never printed: settings show names,
types and public defaults only.
"""
from __future__ import annotations

import ast
import csv
import io
import os
import re
import sys
import warnings
from collections import defaultdict
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
OUT = ROOT / "docs" / "03-reference"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

import datetime as _dt
import subprocess as _sp


def _git_head() -> str:
    try:
        h = _sp.run(["git", "rev-parse", "--short=8", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
        dirty = bool(_sp.run(["git", "status", "--porcelain", "--", "backend", "frontend"], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.strip())
        return h + (" plus uncommitted changes in the working tree" if dirty else "")
    except Exception:
        return "unknown"


SOURCE_COMMIT = _git_head()
GENERATED_ON = _dt.date.today().isoformat()
HEADER = ("> **GENERATED FILE. Do not edit by hand.** Source: {src}. Generated on " + GENERATED_ON + " from commit " + SOURCE_COMMIT + ". "
          "Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.\n\n")


def write(rel: str, text: str) -> None:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def esc(s) -> str:
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def short(s, n=110) -> str:
    s = esc(s)
    return s if len(s) <= n else s[: n - 1] + "…"


def module_of(dotted: str) -> str:
    m = re.match(r"app\.modules\.(\w+)\.", dotted or "")
    if m:
        return m.group(1)
    m = re.match(r"app\.(\w+)", dotted or "")
    return "platform-" + m.group(1) if m else "platform-other"


# ---------------------------------------------------------------- app import
import app.main  # noqa: E402,F401
from app.main import app as fastapi_app  # noqa: E402

SECRET_WORDS = ("SECRET", "KEY", "PASSWORD", "TOKEN", "DATABASE_URL", "CREDENTIAL", "CONN")


# ---------------------------------------------------------------- 1. API reference
def guard_text(route) -> str:
    out: list[str] = []

    def describe(call) -> str | None:
        q = getattr(call, "__qualname__", "") or ""
        base = q.split(".<locals>")[0]
        if base in ("get_db",) or base.startswith("get_db"):
            return None
        if base == "get_current_user":
            return "login"
        if not re.search(r"(require|ensure|can_|tab|guard|access|permission|admin|perm|auth|scope|editor|_lookup|reader|viewer)", base, re.I):
            return None
        vals = []
        code = getattr(call, "__code__", None)
        cells = getattr(call, "__closure__", None)
        if code is not None and cells:
            for name, cell in zip(code.co_freevars, cells):
                try:
                    v = cell.cell_contents
                except ValueError:
                    continue
                label = re.sub(r"_?(key|id)$", "", name) or name
                if isinstance(v, str):
                    vals.append(f"{label}={v}")
                elif isinstance(v, (tuple, list)) and v and all(isinstance(i, str) for i in v):
                    vals.append(f"{label}={'|'.join(v)}")
        order = {"module": 0, "tab": 1, "subtab": 1, "feature": 2, "action": 3}
        vals.sort(key=lambda s: order.get(s.split("=")[0], 9))
        return f"{base}({', '.join(vals)})" if vals else base

    def walk(dep):
        for d in dep.dependencies:
            t = describe(d.call)
            if t and t not in out:
                out.append(t)
            walk(d)

    try:
        walk(route.dependant)
    except Exception:
        pass
    text = "; ".join(out) or "none declared (check the handler body)"
    return short(text, 150)


def model_name(x) -> str:
    if x is None:
        return ""
    return getattr(x, "__name__", None) or short(str(x), 40)


def gen_api() -> dict[str, int]:
    by_mod: dict[str, list] = defaultdict(list)
    for r in fastapi_app.routes:
        if not hasattr(r, "methods") or not getattr(r, "endpoint", None):
            continue
        mod = module_of(getattr(r.endpoint, "__module__", ""))
        body = ""
        try:
            body = ", ".join(sorted({model_name(getattr(p.field_info, "annotation", None)) for p in r.dependant.body_params}))
        except Exception:
            pass
        doc = (r.endpoint.__doc__ or "").strip().split("\n")[0]
        for method in sorted(r.methods - {"HEAD", "OPTIONS"}):
            by_mod[mod].append((r.path, method, r.endpoint.__name__, short(doc, 90), guard_text(r), body, model_name(getattr(r, "response_model", None))))
    counts = {}
    for mod, rows in sorted(by_mod.items()):
        rows.sort(key=lambda x: (x[0], x[1]))
        counts[mod] = len(rows)
        lines = [f"# API reference: {mod}\n", HEADER.format(src="FastAPI route table (`app.main.app.routes`)"),
                 f"{len(rows)} operations. **Access** shows the permission guards found on the route (module, tab, action "
                 "taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.\n",
                 "| Method | Path | Handler | Summary | Access | Request body | Response |", "|---|---|---|---|---|---|---|"]
        for path, method, name, doc, guards, body, resp in rows:
            lines.append(f"| {method} | `{esc(path)}` | `{name}` | {doc} | {guards} | {esc(body)} | {esc(resp)} |")
        write(f"api/{mod}.md", "\n".join(lines) + "\n")
    idx = ["# API reference index\n", HEADER.format(src="FastAPI route table"),
           f"Total operations: **{sum(counts.values())}** across **{len(counts)}** areas. "
           "Interactive docs exist only on non-production environments (`/docs`). "
           "\n",
           "| Area | Operations | File |", "|---|---|---|"]
    for mod, n in sorted(counts.items()):
        idx.append(f"| {mod} | {n} | [{mod}.md]({mod}.md) |")
    write("api/README.md", "\n".join(idx) + "\n")
    return counts


# ---------------------------------------------------------------- 2. Database dictionary
def gen_database() -> dict[str, int]:
    from app.db.base import Base
    table_mod: dict[str, str] = {}
    table_cls: dict[str, tuple[str, str]] = {}
    for mp in Base.registry.mappers:
        t = getattr(mp, "local_table", None)
        if t is None:
            continue
        cls = mp.class_
        table_mod.setdefault(t.name, module_of(cls.__module__))
        table_cls.setdefault(t.name, (cls.__name__, (cls.__doc__ or "").strip().split("\n")[0]))
    by_mod: dict[str, list] = defaultdict(list)
    for name, t in Base.metadata.tables.items():
        by_mod[table_mod.get(name, "platform-shared")].append(t)
    fk_cross: list[tuple[str, str, str, str]] = []
    counts = {}
    for mod, tables in sorted(by_mod.items()):
        tables.sort(key=lambda t: t.name)
        counts[mod] = len(tables)
        lines = [f"# Database dictionary: {mod}\n", HEADER.format(src="SQLAlchemy metadata (`app.db.base.Base`)"),
                 f"{len(tables)} tables. Type names are the SQLAlchemy types; `PK` primary key, `FK` foreign key, `NN` not null, `U` unique.\n"]
        for t in tables:
            cls, doc = table_cls.get(t.name, ("(association or unmapped)", ""))
            lines += [f"## `{t.name}`\n", f"Model: `{cls}`. {esc(doc)}\n",
                      "| Column | Type | Flags | Default | References |", "|---|---|---|---|---|"]
            for c in t.columns:
                flags = []
                if c.primary_key:
                    flags.append("PK")
                if not c.nullable:
                    flags.append("NN")
                if c.unique:
                    flags.append("U")
                fks = ", ".join(sorted(f"{fk.column.table.name}.{fk.column.name}" for fk in c.foreign_keys))
                for fk in c.foreign_keys:
                    other = table_mod.get(fk.column.table.name, "platform-shared")
                    if other != mod:
                        fk_cross.append((mod, t.name, other, fk.column.table.name))
                dflt = ""
                if c.default is not None:
                    a = getattr(c.default, "arg", None)
                    dflt = "fn" if callable(a) else short(a, 30)
                elif c.server_default is not None:
                    dflt = "db: " + short(getattr(c.server_default, "arg", c.server_default), 30)
                col_type = short(str(c.type), 40)
                lines.append(f"| `{c.name}` | {esc(col_type)} | {' '.join(flags)} | {esc(dflt)} | {esc(fks)} |")
            idxs = sorted(t.indexes, key=lambda i: i.name or "")
            if idxs:
                lines.append("\nIndexes: " + "; ".join(f"`{i.name}` ({', '.join(c.name for c in i.columns)}){' unique' if i.unique else ''}" for i in idxs))
            lines.append("")
        write(f"database/{mod}.md", "\n".join(lines) + "\n")
    idx = ["# Database dictionary index\n", HEADER.format(src="SQLAlchemy metadata"),
           f"**{sum(counts.values())} tables** in **{len(counts)}** areas.\n",
           "| Area | Tables | File |", "|---|---|---|"]
    for mod, n in sorted(counts.items()):
        idx.append(f"| {mod} | {n} | [{mod}.md]({mod}.md) |")
    cross = defaultdict(int)
    for a, _, b, _ in fk_cross:
        cross[(a, b)] += 1
    idx += ["\n## Cross-area foreign keys\n", "Where one area's table points at another area's table (a coupling map).\n",
            "| From area | To area | Foreign keys |", "|---|---|---|"]
    for (a, b), n in sorted(cross.items(), key=lambda x: (-x[1], x[0])):
        idx.append(f"| {a} | {b} | {n} |")
    write("database/README.md", "\n".join(idx) + "\n")
    return counts


# ---------------------------------------------------------------- 3. Migrations
def gen_migrations() -> int:
    vdir = BACKEND / "alembic" / "versions"
    revs = {}
    for f in vdir.glob("*.py"):
        s = f.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"^revision\s*(?::\s*\w+)?\s*=\s*['\"](\w+)['\"]", s, re.M)
        d = re.search(r"^down_revision\s*(?::[^=]+)?=\s*(.+)$", s, re.M)
        cd = re.search(r"Create Date:\s*([\d\-: .]+)", s)
        doc = re.search(r'^"""(.*?)(?:\n|""")', s, re.M | re.S)
        if not m:
            continue
        downs = re.findall(r"['\"](\w+)['\"]", d.group(1)) if d else []
        revs[m.group(1)] = (downs, (cd.group(1).strip()[:10] if cd else ""), (doc.group(1).strip() if doc else f.stem)[:110], f.name)
    referenced = {x for v in revs.values() for x in v[0]}
    heads = [r for r in revs if r not in referenced]
    rows = sorted(revs.items(), key=lambda kv: (kv[1][1], kv[0]))
    lines = ["# Migration history\n", HEADER.format(src="`backend/alembic/versions`"),
             f"**{len(revs)} migrations.** Heads found: **{len(heads)}** ({', '.join(heads) or 'none'}). The release rule is exactly one head and a linear chain.\n",
             "| Created | Revision | Previous | Description | File |", "|---|---|---|---|---|"]
    for rev, (downs, cd, doc, fn) in rows:
        lines.append(f"| {cd} | `{rev}` | {esc(', '.join(f'`{d}`' for d in downs))} | {esc(doc)} | `{fn}` |")
    write("database/migrations-history.md", "\n".join(lines) + "\n")
    return len(revs)


# ---------------------------------------------------------------- 4. Permissions, approvals, events, jobs, settings
def gen_permissions() -> None:
    from app.core import permission_registry as pr
    lines = ["# Permission catalogue\n", HEADER.format(src="`app/core/permission_registry.py`"),
             "Permission id format: `module:tab:action`. Feature id: `module:tab.feature:action`. "
             "The Role editor shows exactly these modules (no phantom modules). Authority comes from the ticked grant; data scope is set separately per module.\n",
             f"Actions: {', '.join(pr.ACTIONS)}.\n"]
    for mk, m in pr.MODULES.items():
        lines.append(f"## {m['label']} (`{mk}`)\n")
        lines += ["| Tab | Tab id | Actions |", "|---|---|---|"]
        for tk, label in m["subtabs"].items():
            acts = m["actions"].get(tk) or []
            lines.append(f"| {esc(label)} | `{tk}` | {esc(', '.join(acts))} |")
        feats = pr.FEATURES.get(mk) or {}
        if feats:
            lines += ["\nFeatures (sub-tabs, sections, extra actions):\n", "| Tab | Feature | Kind | Label | Hint |", "|---|---|---|---|---|"]
            for tk, items in feats.items():
                for f in items:
                    lines.append(f"| `{tk}` | `{f[0]}` | {esc(f[2])} | {esc(f[1])} | {short(f[4] if len(f) > 4 else '', 100)} |")
        lines.append("")
    write("permissions.md", "\n".join(lines) + "\n")


def gen_approvals() -> None:
    from app.modules.organization.services import approval_engine as eng
    tts = eng.transaction_types()
    lines = ["# Approval document types\n", HEADER.format(src="`approval_engine.transaction_types()`"),
             f"**{len(tts)} document types** go through the central approval engine. Workflows start **{'ON' if eng.WORKFLOWS_ON_BY_DEFAULT else 'OFF'}** by default; "
             "an admin switches each one on in Organization > Approval workflows. One workflow per document type; roles only name approvers.\n",
             "| Key | Module | Label | Self-approval default | Distinct approvers | Permission required | Default stages |", "|---|---|---|---|---|---|---|"]
    for key, tt in sorted(tts.items()):
        stages = " > ".join(esc(getattr(s, "name", "")) for s in (tt.default_stages or []))
        lines.append(f"| `{key}` | {esc(tt.module_key)} | {esc(tt.label)} | {'yes' if tt.allow_self_approval else 'no'} | "
                     f"{'yes' if tt.distinct_approvers else 'no'} | {'yes' if tt.require_permission else 'no'} | {short(stages, 90)} |")
    write("approval-types.md", "\n".join(lines) + "\n")


def gen_events() -> None:
    from app.core import notification_events as ne
    lines = ["# Notification events\n", HEADER.format(src="`app/core/notification_events.py`"),
             "Channels: " + ", ".join(ne.CHANNEL_LABELS.values()) + ". Role > Notifications decides who gets what; defaults below apply until customised.\n"]
    total = 0
    for mod, evs in sorted(ne.EVENTS.items()):
        lines += [f"## {mod}\n", "| Event | Label | Trigger | Needs access | Kind | Default channels |", "|---|---|---|---|---|---|"]
        for key, e in sorted(evs.items()):
            total += 1
            lines.append(f"| `{key}` | {esc(e.get('label'))} | {short(e.get('trigger'), 100)} | `{esc(e.get('access'))}` | {esc(e.get('kind'))} | {esc(', '.join(e.get('default_channels') or []))} |")
        lines.append("")
    lines += ["## Direct notifications (one recipient, registered by type)\n", "| Type | Module | Label | Recipient |", "|---|---|---|---|"]
    from app.core.notification_events import DIRECT_BY_TYPE
    for t, (mod, key) in sorted(DIRECT_BY_TYPE.items()):
        spec = ne.direct_spec(t)
        d = (spec[1] if spec else {}) or {}
        lines.append(f"| `{t}` | {esc(mod)} | {esc(d.get('label'))} | {short(d.get('recipient'), 80)} |")
    lines.insert(2, f"{total} role-routed events and {len(DIRECT_BY_TYPE)} direct types.\n")
    write("notification-events.md", "\n".join(lines) + "\n")


def gen_jobs() -> None:
    from app.core import jobs
    # Every job the scheduler starts: read the add_job(...) calls in main.py (startup) and core/jobs.py.
    sched: dict[str, dict] = {}
    for rel in ("app/main.py", "app/core/jobs.py"):
        try:
            tree = ast.parse((BACKEND / rel).read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_job":
                kw = {k.arg: k.value for k in node.keywords if k.arg}
                jid = ast.literal_eval(kw["id"]) if "id" in kw and isinstance(kw["id"], ast.Constant) else None
                if not jid:
                    continue
                func = ast.unparse(node.args[0]) if node.args else ""
                trig = ast.unparse(node.args[1]) if len(node.args) > 1 else ast.unparse(kw.get("trigger", ast.Constant("")))
                sched[jid] = {"func": func, "trigger": trig, "source": rel}
    lines = ["# Scheduled jobs\n", HEADER.format(src="`add_job(...)` calls in `app/main.py` and `app/core/jobs.py`, plus `JOB_INFO`"),
             "Jobs run in APScheduler inside the API process, guarded by a database lock so only one run happens at a time. "
             "A repeated failure notifies the admins. Jobs listed in `JOB_INFO` appear in Monitor and can be run now; the others are scheduled only. "
             f"**{len(sched)} scheduled jobs found**, {len(jobs.JOB_INFO)} in the Monitor list.\n",
             "| Job id | Function | Schedule (trigger) | In Monitor list | Safe to re-run |", "|---|---|---|---|---|"]
    for jid in sorted(set(sched) | set(jobs.JOB_INFO)):
        s = sched.get(jid, {})
        info = jobs.JOB_INFO.get(jid)
        lines.append(f"| `{jid}` | `{esc(s.get('func', ''))}` | `{esc(s.get('trigger', 'one-off or dynamic'))}` | "
                     f"{'yes: ' + esc(info.get('label')) if info else 'no'} | {('yes' if info.get('idempotent') else 'no') if info else '-'} |")
    write("scheduled-jobs.md", "\n".join(lines) + "\n")


def gen_settings() -> None:
    from app.core.config import Settings
    lines = ["# Configuration reference (environment variables)\n", HEADER.format(src="`app/core/config.py` `Settings`"),
             "Names, types and public defaults only. **Values are never written here.** Anything marked secret must come from the server environment (Dokploy), never from a file in git.\n",
             "| Variable | Type | Default | Secret |", "|---|---|---|---|"]
    for name, f in Settings.model_fields.items():
        up = name.upper()
        non_secret_shape = any(w in up for w in ("EXPIRE", "MINUTES", "DAYS", "SECONDS", "HOURS", "TTL", "LIFETIME", "ENABLED", "URL_PREFIX"))
        secret = any(w in up for w in SECRET_WORDS) and not non_secret_shape
        default = "(secret, not shown)" if secret else ("(none)" if f.default is None or str(f.default) == "PydanticUndefined" else short(f.default, 60))
        ann = getattr(f.annotation, "__name__", str(f.annotation))
        lines.append(f"| `{name}` | {esc(ann)} | {esc(default)} | {'yes' if secret else 'no'} |")
    write("configuration.md", "\n".join(lines) + "\n")


# ---------------------------------------------------------------- 5. Code reference (backend, frontend, tests)
def sig(node) -> str:
    try:
        a = ast.unparse(node.args)
    except Exception:
        a = "..."
    return short(f"{'async ' if isinstance(node, ast.AsyncFunctionDef) else ''}{node.name}({a})", 110)


def gen_code() -> dict[str, int]:
    groups: dict[str, list[Path]] = defaultdict(list)
    skip = {"tests", "__pycache__", "static"}
    for p in sorted((BACKEND / "app").rglob("*.py")):
        rel = p.relative_to(BACKEND / "app")
        if any(part in skip for part in rel.parts):
            continue
        parts = rel.parts
        grp = parts[1] if parts[0] == "modules" and len(parts) > 2 else "platform-" + (parts[0] if len(parts) > 1 else "root")
        groups[grp].append(p)
    counts = {}
    for grp, files in sorted(groups.items()):
        lines = [f"# Code reference (backend): {grp}\n", HEADER.format(src="Python source parsed with `ast` (no code is executed)"),
                 "Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.\n"]
        nfun = 0
        for p in files:
            rel = p.relative_to(BACKEND).as_posix()
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            mod_doc = (ast.get_docstring(tree) or "").split("\n")[0]
            items, priv = [], 0
            for n in tree.body:
                if isinstance(n, ast.ClassDef):
                    if n.name.startswith("_"):
                        priv += 1
                        continue
                    bases = ", ".join(ast.unparse(b) for b in n.bases)
                    items.append(f"- class `{n.name}({short(bases, 50)})`: {short((ast.get_docstring(n) or '').split(chr(10))[0], 100)}")
                    for m in n.body:
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith("_"):
                            items.append(f"  - `{sig(m)}`")
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if n.name.startswith("_"):
                        priv += 1
                        continue
                    nfun += 1
                    items.append(f"- `{sig(n)}`: {short((ast.get_docstring(n) or '').split(chr(10))[0], 100)}")
            if items or mod_doc:
                lines.append(f"### `{rel}`\n")
                if mod_doc:
                    lines.append(f"{short(mod_doc, 160)}\n")
                lines += items
                if priv:
                    lines.append(f"- _{priv} private name(s) not listed_")
                lines.append("")
        counts[grp] = len(files)
        write(f"code/backend-{grp}.md", "\n".join(lines) + "\n")
    idx = ["# Code reference index\n", HEADER.format(src="source tree"),
           "Per-area listings of classes and functions:\n",
           "| Area | Python files | File |", "|---|---|---|"]
    for grp, n in sorted(counts.items()):
        idx.append(f"| {grp} | {n} | [backend-{grp}.md](backend-{grp}.md) |")
    idx.append("\nFrontend: [routes, components and libraries](frontend.md).")
    write("code/README.md", "\n".join(idx) + "\n")
    return counts


def gen_frontend() -> None:
    src = FRONTEND / "src"
    pages = defaultdict(list)
    for p in sorted((src / "app").rglob("page.tsx")):
        route = "/" + "/".join(p.parent.relative_to(src / "app").parts)
        parts = route.strip("/").split("/")
        grp = parts[1] if parts[0] == "dashboard" and len(parts) > 1 else (parts[0] or "root")
        pages[grp].append((route if route != "/" else "/", p.relative_to(FRONTEND).as_posix()))
    lines = ["# Frontend reference\n", HEADER.format(src="`frontend/src` (file walk)"),
             f"**{sum(len(v) for v in pages.values())} pages** (Next.js App Router). `[id]` segments are signed record references, never raw ids.\n"]
    for grp, rows in sorted(pages.items()):
        lines += [f"## {grp} ({len(rows)})\n", "| Route | File |", "|---|---|"]
        lines += [f"| `{r}` | `{f}` |" for r, f in rows]
        lines.append("")
    for folder, title in (("components", "Components"), ("lib", "Libraries and helpers"), ("hooks", "Hooks"), ("store", "State stores")):
        base = src / folder
        if not base.exists():
            continue
        lines += [f"## {title}\n", "| File | Exports |", "|---|---|"]
        for p in sorted(base.rglob("*")):
            if p.suffix not in (".ts", ".tsx") or "configs" in p.parts or "node_modules" in p.parts:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            names = re.findall(r"export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class|type|interface)\s+(\w+)", txt)
            if names:
                lines.append(f"| `{p.relative_to(FRONTEND).as_posix()}` | {short(', '.join(dict.fromkeys(names)), 120)} |")
        lines.append("")
    write("code/frontend.md", "\n".join(lines) + "\n")


def gen_tests() -> None:
    rows = defaultdict(list)
    mods = ["accounts", "crm", "design", "electrical", "erp", "hr", "hydraulic", "maintenance", "organization", "p2p", "production",
            "products", "projects", "quality", "rnd", "sales", "service", "store", "approval", "auth", "permission", "scope", "audit"]
    total = 0
    for p in sorted((BACKEND / "app" / "tests").rglob("test_*.py")):
        n = len(re.findall(r"^\s*(?:async\s+)?def test_", p.read_text(encoding="utf-8", errors="ignore"), re.M))
        total += n
        stem = p.stem[5:]
        mod = next((m for m in mods if stem.startswith(m) or ("_" + m) in stem), "cross-cutting")
        rows[mod].append((p.name, n))
    e2e = list((FRONTEND / "e2e").glob("*.spec.ts")) if (FRONTEND / "e2e").exists() else []
    lines = ["# Test inventory\n", HEADER.format(src="`backend/app/tests` and `frontend/e2e`"),
             f"**{total} backend test functions** in {sum(len(v) for v in rows.values())} files; {len(e2e)} browser (Playwright) spec files. "
             "\n"]
    for mod, items in sorted(rows.items()):
        lines += [f"## {mod} ({sum(n for _, n in items)} tests)\n", "| File | Tests |", "|---|---|"]
        lines += [f"| `{f}` | {n} |" for f, n in items]
        lines.append("")
    if e2e:
        lines += ["## Browser specs\n", "| File |", "|---|"] + [f"| `{p.name}` |" for p in sorted(e2e)]
    write("testing-inventory.md", "\n".join(lines) + "\n")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    stats["api"] = gen_api()
    stats["db"] = gen_database()
    stats["migrations"] = gen_migrations()
    gen_permissions(); gen_approvals(); gen_events(); gen_jobs(); gen_settings()
    stats["code"] = gen_code()
    gen_frontend(); gen_tests()
    readme = ["# Reference (generated)\n", HEADER.format(src="the running code"),
              "Facts derived directly from the code, refreshed every Friday. Narrative documents link here instead of copying numbers, so they cannot drift.\n",
              "| Reference | What it answers |", "|---|---|",
              "| [API](api/README.md) | every endpoint, its access guards, request and response models |",
              "| [Database dictionary](database/README.md) | every table and column, keys, indexes, cross-area links |",
              "| [Migration history](database/migrations-history.md) | the Alembic chain, head check |",
              "| [Permissions](permissions.md) | modules, tabs, actions, features |",
              "| [Approval types](approval-types.md) | which documents use the approval engine, default stages |",
              "| [Notification events](notification-events.md) | who is told what, on which channel |",
              "| [Scheduled jobs](scheduled-jobs.md) | background jobs |",
              "| [Configuration](configuration.md) | environment variables (names only) |",
              "| [Code reference](code/README.md) | backend classes and functions, frontend pages and components |",
              "| [Test inventory](testing-inventory.md) | tests per area |"]
    write("README.md", "\n".join(readme) + "\n")
    print("operations:", sum(stats["api"].values()), "tables:", sum(stats["db"].values()), "migrations:", stats["migrations"],
          "code groups:", len(stats["code"]))


if __name__ == "__main__":
    main()
