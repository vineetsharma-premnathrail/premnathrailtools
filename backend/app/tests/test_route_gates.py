"""Every gate locked (security Phase 5, 2026-11-27).

Every API route must do one of these:
- depend on a permission gate (require_* / ensure_* / a scoped path dependency), or
- be listed in route_gate_allowlist.tsv with a class and a reason: PUBLIC (sign-in flow,
  signed email/share links, health), SELF-SERVICE (only the caller's own data),
  OK-INTERNAL (the body or a nested dependency checks permission and data scope),
  FIXED / GAP-FIXED (gate added in the body), KNOWN-GAP (found, fix pending).

A new route that only checks "is logged in" (or nothing) fails this test until it gets
a permission dependency or a reviewed allowlist line. Do not add a line just to make the
test pass: add the require_* gate instead, or write down why the route is safe.
"""
from __future__ import annotations

import csv
from pathlib import Path

from fastapi.routing import APIRoute

from app.main import app

ALLOWLIST = Path(__file__).with_name("route_gate_allowlist.tsv")
GATE_MARKERS = ("require_", "ensure_", "permission", "scope_path_record", "_gate", "check_")
KNOWN_GAP_LIMIT = 0  # Phase 5 P2P review gaps all fixed; this number may only go down


def _walk(routes, prefix: str, extra: list, out: list) -> list:
    for r in routes:
        if isinstance(r, APIRoute):
            out.append((prefix + r.path, r, extra))
        elif type(r).__name__ == "_IncludedRouter":  # FastAPI >= 0.16x lazy include
            ctx = r.include_context
            walk_extra = extra + list(getattr(ctx, "dependencies", None) or [])
            _walk(r.original_router.routes, prefix + (getattr(ctx, "prefix", "") or ""), walk_extra, out)
        elif hasattr(r, "routes") and not hasattr(r, "app"):
            _walk(r.routes, prefix + getattr(r, "path", ""), extra, out)
    return out


def _dep_names(dependant, acc: list) -> list:
    for d in dependant.dependencies:
        c = d.call
        name = getattr(c, "__qualname__", None) or getattr(c, "__name__", None) or type(c).__name__
        acc.append(f"{getattr(c, '__module__', '')}.{name}")
        _dep_names(d, acc)
    return acc


def _is_real_api_path(path: str) -> bool:
    # Some tests mount extra routers on the shared app at made-up prefixes (/ld, /qmax,
    # /__test_boom_*); production serves the API under /api/ plus "/" and "/health".
    return path.startswith("/api/") or path in ("/", "/health")


def _ungated_routes() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for path, route, extra in _walk(app.routes, "", [], []):
        if not _is_real_api_path(path):
            continue
        names = " ".join(_dep_names(route.dependant, []) + [str(getattr(d, "dependency", d)) for d in extra])
        if any(marker in names for marker in GATE_MARKERS):
            continue
        for method in route.methods - {"HEAD", "OPTIONS"}:
            found.add((method, path))
    return found


def _allowlist() -> dict[tuple[str, str], tuple[str, str]]:
    rows = {}
    with ALLOWLIST.open(encoding="utf-8") as fh:
        for row in csv.reader(fh, delimiter="\t"):
            if not row or row[0] == "METHOD":
                continue
            rows[(row[0], row[1])] = (row[2], row[3] if len(row) > 3 else "")
    return rows


def test_route_inventory_is_not_empty():
    # Guards the walker itself: a FastAPI upgrade that changes the router internals must not
    # silently turn this test into a no-op.
    assert len(_walk(app.routes, "", [], [])) > 1500


def test_every_route_has_a_gate_or_a_reviewed_reason():
    allow = _allowlist()
    missing = sorted(_ungated_routes() - set(allow))
    assert not missing, (
        "These routes have no permission dependency and no reviewed line in "
        f"{ALLOWLIST.name}. Add a require_* gate (preferred), or - only if the route is "
        "truly public, self-service or checked inside - add METHOD<TAB>PATH<TAB>CLASS<TAB>reason:\n  "
        + "\n  ".join(f"{m} {p}" for m, p in missing)
    )


def test_allowlist_lines_have_a_class_and_a_reason():
    valid = {"PUBLIC", "PUBLIC-TOKEN", "SELF-SERVICE", "OK-INTERNAL", "FIXED", "GAP-FIXED", "KNOWN-GAP"}
    bad = [(k, v) for k, v in _allowlist().items() if v[0] not in valid or len(v[1].strip()) < 10]
    assert not bad, f"Allowlist lines need a valid class and a real reason: {bad[:10]}"


def test_known_gaps_only_go_down():
    gaps = [k for k, v in _allowlist().items() if v[0] == "KNOWN-GAP"]
    assert len(gaps) <= KNOWN_GAP_LIMIT, (
        f"{len(gaps)} KNOWN-GAP routes (limit {KNOWN_GAP_LIMIT}). Fix the route instead of listing a new gap."
    )
