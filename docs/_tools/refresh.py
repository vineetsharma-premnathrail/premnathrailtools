"""One command for the Friday documentation refresh.

    python docs/_tools/refresh.py [--pack] [--skip-reference]

1. regenerates docs/03-reference from the code (uses the backend virtualenv)
2. drafts the weekly change entry from Git (docs/releases/weekly/<date>.md)
3. rebuilds docs/INDEX.md
4. runs the checker (headers, links, secrets, wording)
5. with --pack: builds the PDF documentation pack (docs/_build/pdf)
Nothing is committed or pushed.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def venv_python() -> str:
    for rel in ("backend/venv/Scripts/python.exe", "backend/venv/bin/python"):
        p = ROOT / rel
        if p.exists():
            return str(p)
    return sys.executable


def run(label: str, args: list[str]) -> int:
    print(f"\n=== {label}")
    r = subprocess.run(args, cwd=ROOT)
    return r.returncode


def main() -> int:
    rc = 0
    if "--skip-reference" not in sys.argv:
        rc |= run("1. Regenerate reference (code to docs)", [venv_python(), str(HERE / "gen_reference.py")])
    rc |= run("2. Weekly change draft from Git", [sys.executable, str(HERE / "weekly_changelog.py")])
    rc |= run("3. Rebuild index", [sys.executable, str(HERE / "build_index.py")])
    check = run("4. Check documents", [sys.executable, str(HERE / "check_docs.py")])
    if "--pack" in sys.argv:
        rc |= run("5. Build PDF pack", [sys.executable, str(HERE / "build_pack.py")])
    print("\nDone. Next: review docs/releases/weekly/, update the module documents it lists, fix checker findings, "
          "then commit docs by explicit path (see docs/09-operations/weekly-documentation-update.md).")
    return 1 if check == 1 else 0


if __name__ == "__main__":
    raise SystemExit(main())
