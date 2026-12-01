# Documentation tools

Small scripts that keep the documentation accurate with little effort. Standard library only, except `gen_reference.py` (uses the backend virtualenv) and `build_pack.py` (needs `mistune`, `PyMuPDF` and Chrome).

| Script | What it does | When |
|---|---|---|
| `refresh.py` | Runs everything below in order | Every Friday |
| `gen_reference.py` | Regenerates `docs/12-reference` from the running code: API, database dictionary, migrations, permissions, approval types, notification events, jobs, configuration (names only), code reference, test inventory | Weekly, or after a schema or route change |
| `weekly_changelog.py` | Drafts `docs/releases/weekly/<date>.md` from Git: commits by area, new migrations, modules touched and the documents to review | Weekly |
| `build_index.py` | Builds `docs/INDEX.md` from the document headers, lists documents overdue for review | Weekly |
| `check_docs.py` | Checks headers, relative links, secrets and addresses, SAP wording in user-facing folders. Exit code 1 on a possible secret | Weekly and before a commit |
| `build_pack.py` | Builds the PDF pack in `docs/_build/pdf` (per folder and combined, with bookmarks). `--with-reference` includes the generated reference | When a distributable copy is needed |
| `AGENT_BRIEF.md` | The writing brief used by documentation writers and agents | Reference |

```text
python docs/_tools/refresh.py            # normal Friday run
python docs/_tools/refresh.py --pack     # also build the PDF pack
python docs/_tools/check_docs.py --strict
```

Notes
- `gen_reference.py` imports the application. It reads code and registries only: it does not connect to a database, send mail or start the scheduler.
- Generated files carry no timestamps, so an unchanged system produces an unchanged file and a clean Git diff.
- Nothing here commits or pushes. Documentation is staged by explicit path, like any other change.
- `docs/_build/` is a build output folder; do not commit it.
