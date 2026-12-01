---
doc_id: ERP-CFG-001
title: Configuration
category: Configuration
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, deployment administrators, portal administrators
last_verified: 2026-11-26
review_cycle: Monthly
---

# Configuration

## 1. Purpose
Where each kind of configuration lives, who may change it and how a change reaches the running portal. Variable names and meaning are in [Environment variables](environment-variables.md); the generated list with defaults is [Configuration reference](../12-reference/configuration.md). No values are written here.

## 2. Principle
The portal is coded, not configured by metadata (owner decision): modules, tables, fields and views are changed through code, a migration and a deploy. Administrators change only values that the code declares as adjustable. Code defaults stay live: a stored value exists only while it differs from the default.

## 3. Layers of configuration
| Layer | Where it lives | Who changes it | Takes effect |
|---|---|---|---|
| 1. Environment | `Settings` in `backend/app/core/config.py`, filled from the environment | Deployment administrator | At backend start |
| 2. Build settings | `Dockerfile`, `frontend/next.config.ts`, `frontend/tsconfig.json`, `backend/alembic.ini`, `backend/pytest.ini`, `backend/requirements.txt`, `frontend/package.json` | Developers, through git | Next build or deploy |
| 3. Module settings (gear icon) | Declared in code per module with `register_module_settings`; stored in table `module_settings` | Admin, or a user with the explicit grant `<module>:settings:edit` | At once |
| 4. Roles and permissions | Organization, Role & Permissions (matrix of module, tab, feature, action; data scope; edit and delete scope); catalogue in `core/permission_registry.py` and `core/features/<module>.py` | Admin | At once |
| 5. Approval workflows | Organization, approval workflow per document type; types registered in code with `register_transaction`. New workflows start switched off (`WORKFLOWS_ON_BY_DEFAULT = False`) | Admin or authorised user | At once |
| 6. Notification channels | Role > Notifications (bell, e-mail, Teams per event and role); events registered with `register_event` and `register_direct` | Admin | At once |
| 7. Company data | Organization: company info, partners (`is_partner`), departments, plants, "Reports to" | Admin | At once |
| 8. Scheduled jobs | Registered in `backend/app/main.py`, listed in `JOB_INFO` in `backend/app/core/jobs.py` | Developers | At deploy |

Generated lists for layers 4 to 6 and 8: [Permissions](../12-reference/permissions.md), [Approval types](../12-reference/approval-types.md), [Notification events](../12-reference/notification-events.md), [Scheduled jobs](../12-reference/scheduled-jobs.md).

## 4. Environment (layer 1)
- One settings class reads the process environment and an optional `.env` file in the folder where the backend starts. Extra variables are ignored.
- Two checks run when the settings load: a plain `postgresql://` address is rewritten to the installed driver; a weak or placeholder `SECRET_KEY` is refused when the environment is production or a public address is configured.
- Behind the reverse proxy, `TRUSTED_PROXIES` names the proxy that may set the client address header. Without it, the header is ignored.
- Sign-in, mail, SharePoint, address-lookup and cookie settings are listed in [Environment variables](environment-variables.md).

## 5. Module settings (layer 3)
- A module declares its values once in code: key, group, label, type, default, limits, help text. Types: yes/no, whole number, decimal, text, long text, prefix, single choice, multiple choice, one user, several users, list, structured value.
- Saving checks every value first; one wrong value saves nothing. The error names the field, the rule and the fix.
- Every change and every reset writes an audit entry ("Label: old to new").
- A value can be per plant (plant value, then company value, then code default) when the setting says so.
- Modules that register settings today: Accounts (Finance), CRM, ERP (Service), HR, Maintenance, P2P (Purchase), Store (`modules/<module>/settings.py`). verify: other modules (for example Quality, Production) keep settings in their own tables.
- The settings screen is the gear icon next to the bell in the module, never a tab.

## 6. Build and runtime configuration (layer 2)
| Item | Behaviour |
|---|---|
| Image | One container with backend and frontend. Only the frontend port is exposed; the backend listens inside the container and the frontend forwards `/api/*` to it |
| Start order | Database check, migrations, set portal admin, backend, frontend (`docker-entrypoint.sh`). If the backend stops, the container stops |
| Frontend build | Standalone output; `NEXT_PUBLIC_API_URL` is fixed at build time; framing allowed only from the portal itself and Microsoft Teams domains; security headers (frame, referrer, content type, transport security) are set for all pages |
| Uploads | Frontend proxy accepts up to 200 MB and a 10-minute proxy timeout; files over 20 MB go from the browser to SharePoint directly |
| API docs pages | Off in production |
| Middleware (listed in the order added; the last added, compression, is outermost) | Record references, optimistic lock, idempotency, CSRF origin check, CORS, trusted hosts, logging, audit context, request protection (OWASP), compression (`backend/app/main.py`) |
| Tests | `pytest.ini`: automatic async mode and the markers `finance_proof`, `approvals_default_off`, `buyer_by_category_off` |

Details: [Docker](../07-deployment/docker.md), [Server configuration](../07-deployment/server-configuration.md).

## 7. Changing configuration safely
1. Environment change: set it in the host, redeploy or restart, then check the start log for the check messages (`[db-check]`, `[entrypoint]`).
2. New module setting: add the spec in the module's `settings.py`; no migration is needed unless a new table is used.
3. Permission, approval or notification entries: register in code, deploy, then the admin grants the entry to roles. New entries do not reach users until a role has them.
4. Never put a secret in code, in a document, in an example file or in a test.

## Open points
- verify: the list of modules that call `register_module_settings` is based on a search of the code on 2026-11-26; other modules may hold settings elsewhere.
- verify: exact wording of the Role > Notifications and approval workflow screens (not re-read for this document).
- verify: production values for proxy, host and origin settings (outside the repository).

## Related documents
- [Environment variables](environment-variables.md) · [Configuration reference (generated)](../12-reference/configuration.md) · [Code documentation guide](code-documentation-guide.md)
- [Permission matrix](../04-security/permission-matrix.md) · [Deployment](../07-deployment/deployment.md)
