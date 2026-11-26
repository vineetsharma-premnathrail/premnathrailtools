---
doc_id: ERP-COD-004
title: Project structure
category: Code
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, reviewers
last_verified: 2026-11-26
review_cycle: Monthly
---

# Project structure

## 1. Purpose
The real folder layout of the repository, so a developer knows where a feature, a rule or a document lives. Per-file class and function lists are generated into [Code reference](../12-reference/code/README.md); this document explains the layout, not every file.

## 2. Repository root
| Path | Content |
|---|---|
| `backend/` | FastAPI application, Alembic migrations, tests, local virtual environment (`venv/`, not in git) |
| `frontend/` | Next.js 16 application (App Router, React 19, TypeScript, inline styles) |
| `mobile/` | Flutter Android app (`premnath_erp`, version 1.0.0+1 in `pubspec.yaml`) |
| `desktop/` | Electron shell for Windows (`premnathrail-portal-desktop`, builds an installer with electron-builder) |
| `teams-app/` | Microsoft Teams app manifest (`manifest.json`) and packaging notes (`HOW_TO_PACKAGE.md`) |
| `infra/backup/` | Backup and restore scripts (`backup.sh`, `restore.sh`, `upload.py`, `common.sh`) with an example settings file and a README |
| `docs/` | Controlled documentation (this folder tree) |
| `old_docs/` | Legacy documents; content moves into `docs/` only after it is verified |
| `Dockerfile`, `docker-entrypoint.sh` | One image with backend and frontend; see [Docker](../07-deployment/docker.md) |
| `start.md`, `README.md`, `CLAUDE.md` | Dev commands, project overview (older layout, see Open points), working rules for the AI-assisted workflow |
| `.claude/` | Skills, agent definitions and local settings; never committed |

## 3. Backend (`backend/`)
```
backend/
  alembic.ini
  alembic/            env.py, versions/  (one linear migration chain)
  requirements.txt
  pytest.ini
  scripts/            helper scripts (for example a demo-data seeder)
  app/
    main.py           application, middleware order, router and model registration, scheduled jobs
    auth/             sign-in helpers (JWT handling)
    cli/              commands run by the start script: check_db, set_admin; one-off backfill
    core/             shared platform code (section 3.1)
    db/               base.py, mixins.py, session.py (engine, SessionLocal, get_db)
    middleware/       csrf, record_refs, idempotency, error_handler, owasp, rate_store, file_safety
    modules/          one package per business area (section 3.2)
    static/           logo and static assets
    tasks/            scheduled-job functions (reminders, schedulers)
    tests/            pytest files, conftest.py
    utils/            notifications, email, sharepoint, gstin, docx helpers, templates/
```

### 3.1 `app/core` (shared platform code)
| Area | Files |
|---|---|
| Settings | `config.py` (class `Settings`), `settings_framework.py` (per-module settings screens) |
| Access | `permissions.py`, `permission_registry.py`, `permission_words.py`, `data_scope.py`, `visibility.py`, `sod_rules.py`, `assignee_rules.py` |
| Rules per module | `features/<module>.py` (sub-tab, section and action permissions), `events/<module>.py` (notification events) |
| Notifications | `notification_events.py`, `notify_rules.py`; sending helpers are in `utils/notifications.py` |
| Records | `record_ref.py` (signed links), `sequential_id.py`, `pew_numbers.py`, `optimistic_lock.py`, `audit.py`, `audit_registry.py`, `audit_context.py`, `timeline.py` |
| Errors and checks | `db_errors.py`, `validators.py`, `like.py`, `priority.py` |
| Jobs | `jobs.py` (job list, tracking, locks, missed-run catch-up) |
| Reporting | `reporting/` (engine, registry, providers, dashboards, xlsx, router) |

### 3.2 `app/modules` (business areas)
`accounts`, `crm`, `design`, `electrical`, `erp`, `hr`, `hydraulic`, `main`, `maintenance`, `organization`, `p2p`, `production`, `products`, `projects`, `quality`, `rnd`, `store`, `typing_assist`, and `sales` (retired; the Sales module was removed on 2026-10-30, a few files remain for old data; verify before deleting). The mapping from module to document folder and generated files is in the [module map](../_tools/AGENT_BRIEF.md#3-module-map-document-folder-code-reference-files).

Inside a module (every module has `models/`, `routes/`, `schemas/`; the rest is added when needed):
| Folder or file | Content |
|---|---|
| `models/` | SQLAlchemy models, one file per entity |
| `routes/` | FastAPI routers, one file per sub-area; the router carries its own prefix |
| `schemas/` | Pydantic models: Create, Update, action payloads, Response |
| `services/`, `repositories/` | Business logic and data access in larger modules |
| `service.py` | Small module helpers (for example number generation in `p2p/service.py`) |
| `access.py` | Registers record scope, approval types and audit for the module (for example `accounts/access.py`, `design/access.py`, `erp/access.py`) |
| `reports/` | Word, PDF and Excel builders |
| `tools/` (in `rnd` only) | The R&D calculators. Their formulas and pages are not changed |

Registration is explicit. `app/main.py` imports each router and each model; there is no automatic discovery. Models must also be imported in `alembic/env.py`.

## 4. Frontend (`frontend/`)
```
frontend/
  package.json  next.config.ts  tsconfig.json  eslint.config.mjs  playwright.config.ts
  scripts/ui-audit.mjs        static UI rule audit (npm run test:ui)
  e2e/                        Playwright specs
  public/                     static files
  src/
    app/                      layout.tsx, page.tsx, login/, auth/, legal/, dashboard/<module>/...
    components/<module>/      module components and the module navigation bar (<Module>Nav.tsx)
    components/shared/        FormSheet, ui.tsx (shared styles and tables), Select, ManagedDocumentPanel, ApprovalPanel, NavSettingsGear, ModuleSettingsPage
    components/erp/           generic dialogs and inputs used app-wide (ConfirmDialog, PromptDialog, DateField, NotificationBell); the folder name is historical
    components/tour/          guided tour button, context and overlay
    hooks/                    useAuth (useRequireApp), useFitPageTable and others
    lib/                      api.ts, permissions.ts, tabAccess.ts, recordRef.ts, lockVersion.ts, theme.ts, validation.ts, changelog.ts, tour/
    store/authStore.ts        signed-in user state (zustand)
    types/index.ts            shared TypeScript interfaces
    styles/globals.css
```
- Dashboard folders with a landing page: `approvals`, `crm`, `design`, `electrical`, `erp`, `finance`, `hr`, `hydraulic`, `maintenance`, `ongoing-projects`, `organization`, `p2p`, `production`, `products`, `projects`, `quality`, `rnd`, `store`, `users`, plus `app` (mobile app page) and `windows-app` (desktop app page). Other folders (for example Project Management, vendors) hold sub-pages only; the generated [frontend reference](../12-reference/code/frontend.md) lists every route.
- Page pattern per module: `page.tsx` list, `new/page.tsx` create, `[id]/page.tsx` detail. Page links carry a signed reference, not a raw id.
- Guided tours: one config per page in `src/lib/tour/configs/`, selected by route in `src/lib/tour/registry.ts` and `src/lib/tour/modules/<module>.ts`.
- The production build is `output: "standalone"`; `/api/*` is forwarded by the frontend server to the backend inside the same container.

## 5. Mobile, desktop, Teams
| Part | Layout | Notes |
|---|---|---|
| `mobile/lib/` | `config.dart`, `theme.dart`, `api/api.dart`, `ui/` (form, format, perms), `screens/` (login, home shell), `modules/<module>/` | Same backend API and same permissions; Android only (owner decision 2026-10-30) |
| `desktop/` | `main.js`, `offline.html`, `assets/`, `scripts/make-icon.js` (per `files` in `package.json`) | Windows installer; wraps the web portal |
| `teams-app/` | `manifest.json` | Teams loads the web portal in a frame; the frontend allows framing by Teams domains only |

## 6. Documentation (`docs/`)
Folders `00-overview` to `15-api`, `releases`, `agent-runs` (evidence archive), `_tools` (generators and checkers), `_templates`. The folder map is in the [Documentation standard](../DOCUMENT_CONTROL.md#3-folder-map).

## 7. Placement rules for new code
1. A new endpoint goes in the module that owns the data. Cross-module reads call the other module's service, not its tables, where a service exists.
2. A new shared rule (guard, scope, number series, audit) goes in `app/core`, not inside one module.
3. A new screen follows the module's page pattern and uses the shared components. Do not copy a module's navigation into another module's layout.
4. New tab or module keys must exist in the permission registry first (no module in the role editor without a screen).
5. Never create a parallel migration chain, a second number series for the same thing, or a module-local approver list.

## Open points
- verify: root `README.md` shows `migrations/` and a smaller module list; the real migration folder is `backend/alembic/`.
- verify: whether the Flutter `android/` platform folder is present in the repository (only `pubspec.yaml` and `lib/` were checked).
- verify: remaining files of the retired `sales` package.
- verify: the full list of dashboard sub-folders without a landing page.

## Related documents
- [Code documentation guide](code-documentation-guide.md) · [Coding standards](coding-standards.md)
- [Architecture](../01-architecture/architecture.md) · [LLD](../01-architecture/lld.md) · [Code reference](../12-reference/code/README.md)
- [Mobile app](../05-integration/mobile-app.md) · [Desktop app](../05-integration/desktop-app.md) · [Teams](../05-integration/teams.md)
