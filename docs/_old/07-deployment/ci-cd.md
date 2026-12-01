---
doc_id: ERP-DEP-004
title: CI/CD
category: Deployment
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Project Lead, DevOps, developers
last_verified: 2026-11-25
review_cycle: Monthly
---

# CI/CD

## 1. Status in one paragraph
A GitHub Actions workflow exists as the file `.github/workflows/ci.yml` in the working tree of the repository. On 2026-11-25 it is **not committed**: the `.github/` folder is untracked and is not listed in `.gitignore`. Until it is committed and pushed, **no CI runs**. Deployment today is Dokploy's own autodeploy on every push to `main`; nothing runs tests, lint or type checks automatically, so the manual gate in [QA process](../08-testing/qa-process.md) section 8 and the [Release process](release-process.md) checklist are the only protection. The folders `infra/ci` and `infra/docker` have no files.

## 2. Delivery today
```mermaid
flowchart LR
  A[Developer runs the gate by hand] --> B[git push origin main]
  B --> C[Dokploy Autodeploy builds the root Dockerfile]
  C --> D[Container swap, entrypoint: db check, alembic upgrade head, start]
  D --> E[Production]
  B -.-> W[ci.yml: not committed, so does not run]
```
Caption: current delivery path. A dotted line means "would run if the workflow were committed".

## 3. The workflow file (as written, not yet live)
Triggers: push to `main`, pull requests, and manual run. Permissions: read-only on contents and pull requests. One run per branch at a time; a running job is not cancelled by a newer push.

| Job | Runs when | What it does |
|---|---|---|
| `changes` | always | Decides which side changed (path filter). A docs-only push skips all checks; a manual run checks everything |
| `backend` | backend, Dockerfile, entrypoint or workflow files changed | Python 3.12 with a PostgreSQL 16 service container; installs requirements plus pytest, pytest-asyncio, pytest-xdist, ruff; `ruff` F821 on py312; imports `app.main`; asserts exactly one Alembic head; runs `pytest app/tests` in parallel (`-n auto`) and lists the 15 slowest tests. Timeout 60 minutes |
| `migrations` | backend side changed | `alembic upgrade head` on an empty PostgreSQL 16 (what the container runs on start). Timeout 20 minutes |
| `frontend` | frontend, Dockerfile or workflow files changed | Node 22; `npm ci`; `npx tsc --noEmit`; `npm run test:ui`; `npm run build`. Timeout 30 minutes |
| `deploy` | push to `main`, no check failed or cancelled | Calls the Dokploy deploy API only when the three repository secrets `DOKPLOY_URL`, `DOKPLOY_API_KEY`, `DOKPLOY_APP_ID` are set; otherwise prints a notice and does nothing |

The database settings in the workflow belong to a throw-away container created for the run; they are not real credentials. No other secret is used.

## 4. Turning it into a real gate (needs the owner)
The header of `ci.yml` describes two steps that must happen together:
1. In the Dokploy panel create an API key, note the application id, and switch Autodeploy **off** for the application.
2. In the GitHub repository add the three secrets named above.

From then on a push deploys only when every applicable check is green. Doing only one step is unsafe: secrets set and Autodeploy still on means two deploys per push; Autodeploy off and no secrets means no deploy at all.

Pitfalls to decide before adopting:
- The push already reached `main` before the checks run, so a red check stops the deploy but the commit stays on `main`; fix forward or revert.
- Pushing `ci.yml` is itself a push to `main`; with Autodeploy on it deploys like any other push.
- The workflow comment says the suite is slow on one CPU, which is why it uses `-n auto`. verify: real run time on GitHub-hosted runners, and Actions minutes cost.
- Layout tests (Playwright) are not in the workflow; they need a signed-in session.
- `pip-audit` is not in the workflow. Dependency audit stays manual. verify: add as a job or as a weekly run.
- verify: that `pytest-xdist` works with the in-memory test database in every worker (each worker has its own database by design).
- verify: `dorny/paths-filter` and other third-party actions are pinned to the versions the owner accepts.

## 5. Build and test commands (same as the gate)
| Check | Command |
|---|---|
| Undefined names on Python 3.12 | `cd backend` then `ruff check --select F821 --target-version py312 app alembic` |
| App imports | `python -c "import app.main"` |
| One Alembic head | `alembic heads` |
| Backend tests | Locally `pytest app/tests -q`. The workflow runs `python -m pytest app/tests -q -p no:cacheprovider -n auto --durations=15` (needs `pytest-xdist`), so local and CI commands differ |
| Types | `cd frontend` then `npx tsc --noEmit` |
| UI rules | `npm run test:ui` |
| Build | `npm run build` |

## 6. Versions
Production runs Python 3.12 and Node 22. A developer machine runs Python 3.14 (annotations are evaluated lazily, which hides missing imports). The workflow uses 3.12 and 22 to match production.

## 7. Secrets
Never in the repository, in workflow files, in logs or in documents. Production values live in the Dokploy application environment. Pipeline credentials (Dokploy API key and application id) live in the GitHub repository secrets. If a secret appears in a commit, tell the owner at once; rotating the secret is required because removing it from history does not make it safe.

## Open points
- verify: owner decision to commit `.github/workflows/ci.yml` and to switch Autodeploy off for a real gate.
- verify: owner policy on branch protection; the owner pushes straight to `main` (no branches or pull requests), so checks can only report or gate the deploy, not block the push.
- verify: image registry and promotion are not used; Dokploy builds from source.

## Related documents
[Release process](release-process.md) · [Deployment guide](deployment.md) · [Docker](docker.md) · [QA process](../08-testing/qa-process.md) · [Test plan](../08-testing/test-plan.md)
