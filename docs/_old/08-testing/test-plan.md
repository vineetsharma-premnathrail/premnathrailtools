---
doc_id: ERP-QA-001
title: Test plan and strategy
category: Testing
status: Draft
version: 1.1
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers, QA, product owner
last_verified: 2026-11-25
review_cycle: Monthly
---

# Test plan and strategy

## 1. Purpose
This plan says what is tested, at which level, with which tool, in which environment, and when testing is good enough to release. Counts of test files and test functions change every week, so they are not copied here. See the generated [Testing inventory](../12-reference/testing-inventory.md). How a change is judged done and released is in [QA process](qa-process.md) (ERP-QA-002) and [Release process](../07-deployment/release-process.md) (ERP-DEP-001).

## 2. Scope
| In scope | Out of scope |
|---|---|
| Backend API, business rules, permissions, data scope, approvals, numbering, posting (stock and ledger) | Load and stress testing (see `01-architecture` performance notes) |
| Frontend type safety, UI rules audit, layout at laptop and phone width | Unit tests of React components (no jest or vitest script exists in `frontend/package.json`) |
| Database migrations on a fresh PostgreSQL | Penetration testing detail (kept in summarised form in `04-security`) |
| Acceptance by business users (UAT) | Android app tests (`mobile/`; verify: separate plan needed) |
| R&D calculator pages: tests are run read-only | Any change to R&D calculator formulas or their expected values (owner rule: never touched) |

Only modules that are live are in the release scope. By owner decision on 2026-11-05 and 2026-11-06 the live modules are Dashboard, My Approvals, Service Module, R&D, CRM, Procurement, Store & Inventory, Project Management, Finance & Accounting, Organization, and the incoming-inspection part of Quality. Other modules are tested when the owner asks for them. A change in an upcoming module must never break a live flow.

## 3. Test levels
| Level | What it proves | Tool and where |
|---|---|---|
| Static checks | No undefined names on Python 3.12, no type errors, UI rules respected | `ruff` (F821, py312), `npx tsc --noEmit`, `npm run test:ui` |
| Unit and rule tests | One rule or function: permission registry, number series, record references, LaTeX escaping | `pytest`, files under `backend/app/tests` |
| API integration tests | Route, permission, data scope, database, response, real error text | `pytest` with FastAPI `TestClient` and an in-memory SQLite database |
| Workflow tests | A multi-step process: for example request, approve, order, receive, stock | `pytest` (for example the P2P and approval files) |
| Database tests | Migration chain and fresh install; row locks and concurrency | `alembic heads`, `alembic upgrade head` on an empty PostgreSQL in CI; the one PostgreSQL-only test `test_gl_posting_concurrency_pg.py` skips when no server is reachable |
| Browser layout tests | Every static dashboard page at laptop 1366 px and phone 390 px | Playwright specs in `frontend/e2e` (`npm run test:ui:layout`) |
| Manual UAT | The business flow works for the people who use it | [UAT](uat.md) |

Test files are flat `test_<area>_<topic>.py` files. The folders `unit/`, `integration/` and `e2e/` under `backend/app/tests` are not used as a classification. Classify by what a test does, not by folder.

## 4. Tools
| Tool | Command (from the folder shown) | Notes |
|---|---|---|
| pytest | `cd backend` then `pytest app/tests/<file>.py -q` | `backend/pytest.ini`: `asyncio_mode = auto`; markers `finance_proof`, `approvals_default_off`, `buyer_by_category_off` |
| ruff | `cd backend` then `ruff check --select F821 --target-version py312 app alembic` | Mirrors production Python 3.12. The local machine runs Python 3.14, which hides missing imports |
| tsc | `cd frontend` then `npx tsc --noEmit` | Run whenever a `.ts` or `.tsx` file changed |
| UI audit | `cd frontend` then `npm run test:ui` (`npm run test:ui:warn` also lists warnings) | Static scan by `frontend/scripts/ui-audit.mjs`; no server needed; must report 0 errors. R&D calculator pages are excluded by design |
| Playwright layout | `npm run test:ui:login` once, then `npm run test:ui:layout` | Needs the app running and a saved sign-in in `frontend/e2e/.auth/state.json` (git-ignored). Uses Microsoft Edge. Never run against production data |
| ESLint | `npm run lint` | Exists but is not a gate |
| pytest-xdist | `-n auto` in CI | verify: it is installed by the CI workflow, not listed in `backend/requirements.txt`; confirm before using it locally |

A full backend run takes a long time (minutes, many files). Run the narrow file first, then the area, then the full suite only before a release or after touching shared code. Do not use `sleep` loops; run long suites in the background and read the log.

## 5. Environments
| Environment | Used for | Rules |
|---|---|---|
| Automated test database | pytest | In-memory SQLite, built once per test process, rows emptied after each test. Production is never touched. Postgres-only behaviour (row locks, real constraints, JSONB) is not covered by SQLite; use the `_pg` test pattern or CI migrations job |
| Developer machine | Manual checks, Playwright | Local servers on ports 3000 and 8000 belong to the developer. A test run must not start, stop or restart them. The local database belongs to the developer; never run seed scripts inside pytest |
| CI (GitHub Actions) | Repeat of lint, tests, migrations, build | Workflow file exists in the working tree but is not committed yet; see [CI/CD](../07-deployment/ci-cd.md) |
| Production | Read-only smoke checks after a release | Public address only, no real credentials in scripts, no create or delete of business data without the owner's say-so. There is no staging environment |

## 6. Test data
- Synthetic and namespaced per test file. No real employee emails, customer names or GST numbers.
- Create master data first (customer, item, vendor, workflow), then the transaction. Purchase request, order and receipt lines carry `store_item_id`; a test that matches items by name is wrong.
- Never depend on test order or leftover rows.
- No network, email or Teams call: tests stub them. The conftest blanks `SENDER_EMAIL` so a developer's own settings cannot mail real people.
- Dates relative to today, not hard-coded years, unless the code itself fixes the year.
- Test defaults that differ from the app (owner decisions, kept so older tests stay valid):

| Fixture or setting | In tests | In the app | Switch |
|---|---|---|---|
| `DEFAULT_DATA_SCOPE` | `organization` | `assigned` | a test about visibility sets the scope itself |
| Approval workflows for a new document type | ON | OFF (owner, 2026-11-07) | marker `approvals_default_off` |
| Buyer by category | ON | OFF (owner, 2026-11-18) | marker `buyer_by_category_off` |
| Finance supporting-document rules | OFF | ON | marker `finance_proof` |

Users created with `assigned_apps` get the legacy permission translation. Users created without it get real roles and deny-by-default; use this kind to test real access control.

## 7. What every change is tested for
Pick what applies, following the [QA process](qa-process.md) regression pack:
1. Allowed and denied for each role: administrator, role with the permission, same module wrong tab, other module, not signed in (401). Out-of-scope record behaves like the module convention.
2. Data scope: own, assigned, department, plant, organization; default scope is `assigned`.
3. Approvals: four-eyes (requester cannot approve own document, administrator included), one workflow per document type, Partners as top approval.
4. Double submit: one record, one number, one posting.
5. Numbers and units: decimals, unit of measure, tax split, financial-year boundary.
6. Lists: empty list, one row, page-size boundaries, search with special characters, default sort by code ascending.
7. Real error text: reason plus how to fix (assert the message, not only the status code).
8. Record links: signed references; a changed link says "Invalid link".
9. Core-flow links stay intact: Customer, BD, R&D, Design/EHP, BOM, Store/Purchase, Production, QC, Dispatch, Commissioning, Machine, Service, Finance.

## 8. Entry and exit criteria
| Stage | Entry | Exit |
|---|---|---|
| Development test | Failing test written for a bug or the new rule | Narrow file and area files green; static checks clean |
| Release candidate | All commits for the push reviewed; no foreign half-done work staged | Release gate in [QA process](qa-process.md) section 8 passed |
| UAT | Feature live in an approved environment; test data and permissions ready | All required scenarios run; no open Blocker or Major defect, or each one accepted in writing by the owner |
| After release | Deploy verified by probe | Smoke test passed; result recorded in the release record |

Suspension: stop and tell the owner when the full suite fails in a file nobody touched (another session may have changed a shared registry), when the local database is behind migrations, or when production shows signs of an empty database.

## 9. Regression
Every fixed bug becomes a permanent test that fails without the fix. Environment bugs get a guard (a pre-push check) instead. The regression pack and the changed-file to suite mapping are in [QA process](qa-process.md) section 5.

## 10. Reporting
Record, per release: commit range, commands run with result, what was not run and why, defects found (link to the register in [Bug tracking](bug-tracking.md)), UAT sign-off. Release records are kept under [releases](../releases/); working records of past requirements are in `docs/agent-runs/`.

## 11. Known gaps
- No component-level frontend tests.
- Layout tests need a developer machine with a saved sign-in; they do not run in CI.
- SQLite does not enforce everything PostgreSQL does.
- CI workflow not yet committed or proven; nothing blocks a push automatically.
- No monitoring-based test (synthetic probe) after deploy; the probe is manual.

## Open points
- verify: whether `pytest-xdist` should be added to a dev requirements file.
- verify: owner decision on a staging environment (none exists; releases go straight to production).
- verify: Android app test approach.
- verify: results of the last full backend run; none is recorded in the repository.

## Related documents
[QA process](qa-process.md) · [UAT](uat.md) · [Bug tracking](bug-tracking.md) · [Testing inventory](../12-reference/testing-inventory.md) · [CI/CD](../07-deployment/ci-cd.md) · [Release process](../07-deployment/release-process.md) · [Permissions](../12-reference/permissions.md)
