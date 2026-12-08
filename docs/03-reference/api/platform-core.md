# API reference: platform-core

> **GENERATED FILE. Do not edit by hand.** Source: FastAPI route table (`app.main.app.routes`). Generated on 2026-12-08 from commit 9d964419 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


21 operations. **Access** shows the permission guards found on the route (module, tab, action taken from the guard); `login` means any signed-in user; `none declared` means the guard sits inside the handler.

| Method | Path | Handler | Summary | Access | Request body | Response |
|---|---|---|---|---|---|---|
| GET | `/api/v1/accounts/settings` | `read_settings` |  | login |  |  |
| PUT | `/api/v1/accounts/settings` | `update_settings` |  | login | dict |  |
| POST | `/api/v1/accounts/settings/reset/{key}` | `reset_setting` |  | login |  |  |
| GET | `/api/v1/crm/settings` | `read_settings` |  | require_tab_access(module=crm, subtab=settings); login |  |  |
| PUT | `/api/v1/crm/settings` | `update_settings` |  | require_tab_access(module=crm, subtab=settings); login | dict |  |
| POST | `/api/v1/crm/settings/reset/{key}` | `reset_setting` |  | require_tab_access(module=crm, subtab=settings); login |  |  |
| GET | `/api/v1/erp/settings` | `read_settings` |  | login |  |  |
| PUT | `/api/v1/erp/settings` | `update_settings` |  | login | dict |  |
| POST | `/api/v1/erp/settings/reset/{key}` | `reset_setting` |  | login |  |  |
| GET | `/api/v1/hr/settings` | `read_settings` |  | require_hr_module; login; require_hr_tab(tabs=settings); require_hr |  |  |
| PUT | `/api/v1/hr/settings` | `update_settings` |  | require_hr_module; login; require_hr_tab(tabs=settings); require_hr | dict |  |
| POST | `/api/v1/hr/settings/reset/{key}` | `reset_setting` |  | require_hr_module; login; require_hr_tab(tabs=settings); require_hr |  |  |
| GET | `/api/v1/p2p/settings` | `read_settings` |  | _settings_viewer; login |  |  |
| PUT | `/api/v1/p2p/settings` | `update_settings` |  | _settings_viewer; login | dict |  |
| POST | `/api/v1/p2p/settings/reset/{key}` | `reset_setting` |  | _settings_viewer; login |  |  |
| GET | `/api/v1/reports/{module}` | `catalogue` |  | login |  |  |
| POST | `/api/v1/reports/{module}/dashboard/{page}` | `run_dashboard` |  | login | dict |  |
| GET | `/api/v1/reports/{module}/dashboard/{page}/export` | `export_dashboard` |  | login |  |  |
| GET | `/api/v1/reports/{module}/{report}` | `run_report` |  | login |  |  |
| GET | `/api/v1/reports/{module}/{report}/export` | `export_report` |  | login |  |  |
| GET | `/api/v1/reports/{module}/{report}/options/{filter_key}` | `filter_options` |  | login |  |  |
