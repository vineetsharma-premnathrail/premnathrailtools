# Code reference (backend): platform-core

> **GENERATED FILE. Do not edit by hand.** Source: Python source parsed with `ast` (no code is executed). Generated on 2026-11-28 from commit ff742397 plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


Public classes and functions with the first line of their docstring. Private names (leading `_`) are counted, not listed.

### `app/core/assignee_rules.py`

Assignee rules: per role, WHO a person may pick in an "Assign to" field.

- `register_pickers(module_key: str, tab_key: str, *pickers: tuple[str, str, str])`: Declare the "Assign to"-style fields of one tab: (feature key, label, hint).
- `catalog()`: 
- `clean_rules(value)`: Validate a role's rules; drop empty ones. Raises ValueError with a
- `allowed_ids(db: Session, user, key: str)`: User ids `user` may pick in this field, or None = no restriction.
- `allowed_payload(db: Session, user, key: str)`: For pickers fed by a generic user list (the frontend filters it):
- `filter_people(db: Session, user, key: str, rows: list, id_of=lambda r: r['id'])`: Keep only the rows (people offered in a picker) `user` may pick.
- `ensure_allowed(db: Session, user, key: str, assignee)`: 403 when `assignee` is outside what `user`'s roles let them pick.
- _2 private name(s) not listed_

### `app/core/audit.py`

Automatic, ORM-level audit trail for records that must be traceable —

- class `AuditSpec()`: 
- `register_audited(model: type, **spec: Any)`: 
- `audited_entity_modules()`: entity_type -> module_key for every registered model, so the audit
- `mask_value(value: Any)`: Identity numbers, bank account numbers and passwords never enter the
- `record_audit(db: Session, *, entity_type: str, entity_id: int \| None, action: str, module_key: str, summary:…`: Explicit audit row for an event the ORM hook can't see as a change
- _14 private name(s) not listed_

### `app/core/audit_context.py`

Request-scoped context (IP, user-agent, raw refresh-token cookie) used to

- `get_request_ip()`: 
- `get_request_user_agent()`: 
- `get_request_refresh_token()`: The raw (unhashed) refresh-token cookie for this request, if any —
- `get_request_method()`: HTTP method of the request being served (None outside a request: jobs, scripts). Lets a data-scope …
- `set_api_source(source: str)`: Called from get_current_user() once it's determined which auth path
- `get_api_source()`: 
- `set_current_user_id(user_id: int)`: Called from get_current_user() once the caller is authenticated, so
- `get_current_user_id()`: 
- class `AuditContextMiddleware(BaseHTTPMiddleware)`: 
  - `async dispatch(self, request: Request, call_next)`
- _2 private name(s) not listed_

### `app/core/audit_registry.py`

Which models the automatic audit trail (app/core/audit.py) covers, and how


### `app/core/config.py`

Application-wide configuration, loaded from environment variables.

- class `Settings(BaseSettings)`: 
  - `allowed_origins_list(self)`
  - `allowed_hosts_list(self)`
  - `azure_api_audiences_set(self)`
  - `azure_sso_client_ids_set(self)`
  - `trusted_proxies_set(self)`
- _1 private name(s) not listed_

### `app/core/data_scope.py`

Data access scope — the "which records" half of authorization.

- class `ScopedModel()`: 
- `register_scoped(model: type, module_key: str, *, owner=(), assigned=(), branch=None, department=None, entity_…`: Declare how a module's record table maps onto data scopes. `owner`
- `scoped_models()`: 
- `default_scope()`: Scope for a module no role of the user sets one for (see module docstring).
- `wider(a: str, b: str)`: 
- `user_scope(user, module_key: str)`: The user's effective scope for one module (see module docstring).
- `edit_key(module_key: str)`: Role.data_scopes key of a module's Edit scope ("crm:edit").
- `user_edit_scope(user, module_key: str, default: str='assigned')`: Which records of a module the user may CHANGE (edit / stage / upload
- `user_branch_ids(db: Session, user, level: str)`: Plants a plant / multi-plant scope covers for `user`.
- `scope_filter(db: Session, user, model: type, level: str \| None=None)`: SQL filter limiting `model` to the user's scope (or to `level`, e.g.
- `apply_scope(query: Query, user, model: type, db: Session \| None=None)`: Limit a list query to the records the user's data scope covers.
- `in_scope(db: Session, user, record)`: 
- `can_change(db: Session, user, record, default: str='assigned')`: True if `record` is inside the user's Edit scope for its module (see
- `ensure_can_change(db: Session, user, record, default: str='assigned', action: str='change')`: 403 with the reason when `record` is outside the user's Edit scope.
- `effective_scopes(user, module_keys)`: {module: view level, "module:edit": edit level} for /auth/me, so
- `ensure_in_scope(db: Session, user, record)`: 403 with the reason when `record` is outside the user's data scope.
- _4 private name(s) not listed_

### `app/core/db_errors.py`

Translate raw database errors into messages a user can act on.

- `humanize(name: str \| None)`: `issue_title` -> `Issue title`; falls back to a neutral word.
- `describe_db_error(exc: DBAPIError)`: Return `(status_code, message)` for a database error we can explain, or
- _7 private name(s) not listed_

### `app/core/events/__init__.py`

Notifiable events, one file per module: each calls


### `app/core/events/accounts.py`

Finance & Accounting notifiable events, PART A — Journals, Purchase, Sales,


### `app/core/events/accounts_b.py`

Finance & Accounting notifiable events, PART B — Bank guarantees, credit


### `app/core/events/crm.py`

CRM notifiable events (see core/notification_events.py).


### `app/core/events/design.py`

Design notifiable events (see core/notification_events.py).


### `app/core/events/direct_crm_library.py`

Direct-notification catalog for CRM › Knowledge Hub (see direct_rnd_crm_projects.py).


### `app/core/events/direct_hr_org.py`

Direct-notification catalog for HR, Organization and the main (users / auth /


### `app/core/events/direct_rnd_crm_projects.py`

Direct-notification catalog for R&D, CRM and Project Management.


### `app/core/events/direct_scheduled.py`

Direct notifications sent by the scheduled jobs (app/tasks/** and


### `app/core/events/direct_service_engineering.py`

Direct notifications of Service & Commissioning (erp), Quality, Electrical,


### `app/core/events/direct_supply_finance.py`

Direct notifications of Procurement (p2p), Store, Finance (accounts) and Production.


### `app/core/events/electrical.py`

Electrical notifiable events (see core/notification_events.py).


### `app/core/events/erp.py`

Service & Commissioning (erp) notifiable events (see core/notification_events.py).


### `app/core/events/hr.py`

HR & Administration notifiable events (see core/notification_events.py).


### `app/core/events/hydraulic.py`

Hydraulic & Pneumatic notifiable events (see core/notification_events.py).


### `app/core/events/maintenance.py`

Maintenance notifiable events (see core/notification_events.py).


### `app/core/events/organization.py`

Organization notifiable events (see core/notification_events.py).


### `app/core/events/p2p.py`

Procurement notifiable events (see core/notification_events.py). Fired from


### `app/core/events/production.py`

Production notifiable events (see core/notification_events.py).


### `app/core/events/projects.py`

Project Management notifiable events (see core/notification_events.py).


### `app/core/events/quality.py`

Quality notifiable events (see core/notification_events.py).


### `app/core/events/rnd.py`

R&D notifiable events (see core/notification_events.py). Fired from


### `app/core/events/security_alerts.py`

Security alerts: tell the portal admin and every Partner when someone changes

- `security_recipients(db: Session)`: The portal admin(s) and every active Partner, each once. The person who
- `security_keys_changed(old: dict \| None, new: dict \| None)`: Notification settings (role.notification_events or a person's overrides) of OUR alert types that di…
- `alert_security(db: Session, event_key: str, title: str, body: str, link: str \| None=None, actor=None, extra_…`: Notify the admin and the Partners about a security-relevant change.
- _2 private name(s) not listed_

### `app/core/events/store.py`

Store notifiable events (see core/notification_events.py). Fired from


### `app/core/features/__init__.py`

Feature declarations (the third permission level: module › tab › feature),


### `app/core/features/accounts.py`

Finance & Accounting features, PART A — Journals, Masters, Payments

- _2 private name(s) not listed_

### `app/core/features/accounts_b.py`

Finance & Accounting features, PART B — Bank & Cash (reconciliation,


### `app/core/features/crm.py`

CRM features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/design.py`

Design features (module › tab › feature). See permission_registry.FEATURES.

- _2 private name(s) not listed_

### `app/core/features/electrical.py`

Electrical features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/erp.py`

Service & Commissioning (erp) features (module › tab › feature). See


### `app/core/features/hr.py`

HR & Administration features (module › tab › feature). See


### `app/core/features/hydraulic.py`

Hydraulic & Pneumatic features (module › tab › feature). See

- _2 private name(s) not listed_

### `app/core/features/maintenance.py`

Maintenance features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/organization.py`

Organization features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/p2p.py`

Procurement features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/production.py`

Production features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/products.py`

CRM › Products (the finished-product master) features (module › tab › feature).


### `app/core/features/projects.py`

Project Management features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/quality.py`

Quality features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/rnd.py`

R&D features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/features/store.py`

Store features (module › tab › feature). See permission_registry.FEATURES.


### `app/core/file_headers.py`

Headers for returning a stored file to the browser.

- `media_type_for(filename: str \| None)`: The type to send, decided by the extension: known viewable/office types as themselves,
- `content_disposition(filename: str \| None, inline: bool=True, default: str='file')`: 
- `file_headers(filename: str \| None, inline: bool=True, default: str='file')`: 
- _2 private name(s) not listed_

### `app/core/import_limits.py`

Size guards shared by every Excel / CSV import.

- `async read_import_upload(file: UploadFile, limit: int=MAX_IMPORT_BYTES)`: Read an uploaded import file, stopping at `limit` bytes.
- `check_import_bytes(raw: bytes, filename: str \| None=None, limit: int=MAX_IMPORT_BYTES)`: Refuse an oversized file, or an .xlsx that unpacks to far more than its size.
- `row_limit(max_rows: int)`: How many lines to read from a sheet that has a header row: the header + max_rows + 1, so a file
- `too_many_rows_message(max_rows: int)`: 
- _1 private name(s) not listed_

### `app/core/jobs.py`

SM36 / SM37 for the APScheduler jobs started in app/main.py.

- `run_tracked(job_id: str, func, triggered_by_id: int \| None=None)`: Run `func()` once, recording a JobRun row. Never raises (the scheduler
- `access_governance_daily()`: 
- `basis_log_prune()`: 
- `instrument_scheduler(scheduler)`: Add the governance jobs and wrap every job with run tracking.
- `last_due_time(trigger, now: datetime, window_seconds: int=MISFIRE_GRACE_SECONDS)`: The latest time in (now - window, now] at which `trigger` should have fired, or None.
- `schedule_missed_runs(scheduler, now: datetime \| None=None)`: The scheduler keeps its jobs in memory, so a deploy/restart across a job's run time
- `register_func(job_id: str, func)`: Make a job runnable from the monitor without a scheduler (tests).
- `job_list()`: 
- `run_now(job_id: str, user_id: int)`: Start a manual run on a background thread (the request returns at once).
- _7 private name(s) not listed_

### `app/core/like.py`

Safe "contains" search for SQL LIKE / ILIKE.

- `like_escape(value: object)`: Make `%`, `_` and `\` in user text match literally inside a LIKE pattern.
- `word_prefix_filter(columns, search: str, contains_columns=(), per_word=None)`: Search-box filter (CRM lists, owner 2026-11-18): every typed word must match

### `app/core/notification_events.py`

Role-based notifications: the catalog of notifiable events and the

- `register_event(module: str, key: str, label: str, trigger: str, access: tuple, *, default_channels: tuple[str…`: Declare a notifiable event.
- `register_direct(module: str, notification_type: str, label: str, recipient: str, trigger: str, *, default_cha…`: Declare a DIRECT notification: the code itself names who gets it (the
- `direct_spec(notification_type: str)`: (event key, spec) of a registered direct notification, else None.
- `resolve_direct_channels(db: Session, users: list[User], key: str, default: list[str])`: Channels each of `users` gets a direct notification `key` on:
- `event_key(module: str, key: str)`: 
- `all_event_keys()`: 
- `catalog()`: What the role editor renders: module -> events (label, trigger, access, kind).
- `clean_subscriptions(value)`: Validate a role's subscriptions; raises ValueError with a clear reason.
- `notify_event(db: Session, background_tasks: BackgroundTasks \| None, module: str, event: str, *, title: str, …`: Send `module.event` to every member of a role subscribed to it who may
- _1 private name(s) not listed_

### `app/core/notify_rules.py`

Admin-configured notification rules, shared by every module's Settings page

- `notification_groups(events: dict[str, tuple[str, str]])`: events: key -> (label, "what triggers it").
- `notification_specs(events: dict[str, tuple[str, str]], user_apps: dict[str, tuple[str, ...]] \| None=None)`: user_apps: event -> modules its recipients may come from (default: the settings module's own).
- `validate_notification_rules(values: dict, events: dict[str, tuple[str, str]])`: 
- `fire_rule(db: Session, background_tasks: BackgroundTasks \| None, module: str, event: str, title: str, messag…`: Apply the admin's rule for `module`/`event`. Bell/Teams rows are added to
- _1 private name(s) not listed_

### `app/core/optimistic_lock.py`

SM12-style concurrent-edit protection (optimistic locking).

- class `StaleRecordError(Exception)`: 
- `message_for(exc: StaleRecordError)`: 
- `parse_target(method: str, path: str, header_value: str \| None)`: 
- class `OptimisticLockMiddleware()`: Pure ASGI: puts the request's lock target on a ContextVar (the dict is
- `register_locked_models()`: 
- `conflict_response(exc: Exception)`: 
- `setup_lock_handlers(app)`: 
- _1 private name(s) not listed_

### `app/core/permission_registry.py`

Catalog of every module, its tabs (and grouped sub-tabs) and the actions

- `register_features(module_key: str, tab_key: str, *features: tuple)`: Declare the features of one tab (call at import time, below).
- `editor_modules()`: MODULES as the Role editor shows them: not-live tabs grouped under NOT_LIVE_GROUP.
- `permission_id(module_key: str, subtab_key: str, action: str)`: 
- `feature_id(module_key: str, tab_key: str, feature_key: str, action: str)`: 
- `all_permission_ids()`: Every concrete id the registry declares (tab and feature ids).
- `is_valid_grant(grant: str)`: A concrete id the registry declares, or a module wildcard
- `is_retired_grant(grant: str)`: 
- `legacy_grant_aliases(grant: str)`: Current ids for a grant of a retired module: Purchase Team (purchase:*)
- `expand_grants(grants)`: Concrete ids for ONE grant list (a role's, or a user's extra grants),
- `expand_grant_sources(*sources)`: Union of expand_grants over several grant lists (each role, the user's
- `is_admin_user(user)`: 
- `has_grant(user, grant: str)`: True if `user` holds this exact `module:tab:action` id. Admins hold
- `can_view_tab(user, module_key: str, subtab_key: str)`: True if `user` may view a module's tab. Deny by default: only an
- `can_perform(user, module_key: str, subtab_key: str, action: str)`: True if `user` may do `action` (create / edit / delete / approve …) on
- `can_feature(user, module_key: str, tab_key: str, feature_key: str, action: str)`: True if `user` may do `action` on a feature of a tab (Inquiry ›
- `can_access_module(user, module_key: str)`: True if `user` can view at least one tab of `module_key`.
- `restricted_subtabs(user)`: module_key -> the tab keys `user` may view, for EVERY module (an empty
- `legacy_erp_permissions(user)`: The old ERP ids (project_view, sr_delete …) `user` effectively holds,
- `standard_module_grants(module_key: str)`: Every grant of a module except AUTHORITY_GRANTS — what a user of it
- `legacy_access(apps, erp_permissions, grants)`: Translate pre-roles access (assigned_apps + opt-in matrix grants +
- `holds_deliberately(user, grant: str)`: True if `user` holds `grant` through their extra grants or a role other
- _9 private name(s) not listed_

### `app/core/permission_words.py`

Permission ids and internal codes in plain words, for anything a user reads

- `humanize(code)`: 'machine_project' -> 'Machine project'; anything else unchanged.
- `action_word(action: str \| None)`: 
- `module_word(module_key: str \| None)`: 
- `tab_words(module_key: str, tab: str)`: 'Group › Tab' (or 'Tab › Feature') for a tab / 'tab.feature' key.
- `words(perm: str \| None)`: A permission id in words; '' for None. Unknown parts are humanized.
- `place(perm: str \| None)`: Where a permission applies, in words: 'CRM › Inquiries & Tenders › Quotations'

### `app/core/permissions.py`

- class `PermissionDenied(HTTPException)`: 403 that carries the permission id it was about, so the refused-request
- `require_app_access(app_name: str)`: Dependency factory: only let through users whose `get_apps()` includes
- `require_any_app_access(*app_names: str)`: Dependency factory: let through users whose `get_apps()` includes
- `require_tab_access(module_key: str, subtab_key: str)`: Dependency factory: 403s a user without `view` on `subtab_key` in the
- `require_tab_action(module_key: str, subtab_key: str, action: str)`: Dependency factory: 403s a user without `action` on `subtab_key` in the
- `ensure_tab_action(user: User, module_key: str, subtab_key: str, action: str)`: Inline form of require_tab_action, for checks that depend on the
- `require_feature_action(module_key: str, tab_key: str, feature_key: str, action: str)`: Dependency factory for a feature inside a tab (Inquiry › Quotations ›
- `ensure_feature_action(user: User, module_key: str, tab_key: str, feature_key: str, action: str)`: Inline form of require_feature_action.
- `record_owner_id(record)`: The id of whoever created `record`, read from the first creator-style
- `ensure_can_delete(user: User, record, module_key: str, subtab_key: str, what: str='record')`: The company-wide delete rule: you need 'Delete' on the tab AND you can
- `has_erp_permission(user: User, permission: str)`: True if `user` may do a legacy ERP action id ("project_edit",
- _3 private name(s) not listed_

### `app/core/pew_numbers.py`

PEW-<N>: ONE number series for every project of the company. It continues the

- `pew_base(number: str \| None)`: The digits right after 'PEW-' (PEW-17A -> 17, PEW-34-A1 -> 34); 0 when none
- `normalise_serial(serial: str \| None)`: A serial that starts with PEW- (any case, surrounding spaces) is stored as PEW-... in
- `next_pew_number(db: Session, on: date \| None=None)`: PEW-<highest used + 1> across machines, PM projects (incl. those created from Sales Orders) and veh…
- `pm_project_for_serial(db: Session, serial: str \| None)`: The PM project a machine belongs to by number: its code equals the serial or the
- `link_machine_to_project(db: Session, machine)`: Sets machine.pm_project_id from its serial when it has no link yet (an explicit
- `pew_number_taken(db: Session, number: str, *, exclude_pm_id: int \| None=None)`: Who already holds `number`, for a clear refusal; None = free. A machine holds it when
- _1 private name(s) not listed_

### `app/core/priority.py`

Two-value priority used app-wide: Standard (default) and Urgent.

- `parse_priority(v: str \| None, default: str=DEFAULT_PRIORITY)`: Return 'standard' or 'urgent' (any case). Empty -> default. Else HTTP 422.
- `map_legacy_priority(v: str \| None)`: For imports only: urgent / critical / high -> urgent, everything else -> standard.
- `priority_rank(v: str \| None)`: Sort rank for a stored value; unknown/legacy values sort as the mapped value.
- `priority_label(v: str \| None)`: 'Standard' or 'Urgent' for any stored value (legacy values are mapped).
- `coerce_priority_field(v: str \| None, *, blank_to: str \| None=None)`: For pydantic field validators: None stays None, a blank becomes `blank_to`, anything else

### `app/core/record_ref.py`

Tamper-proof record references for page URLs.

- `encode_ref(record_id: int)`: 
- `decode_ref(ref: str)`: 
- `add_refs(data)`: Walk decoded JSON and put `<key>_ref` beside every integer `id` /
- _5 private name(s) not listed_

### `app/core/reporting/__init__.py`

Shared reports framework (see registry.py for the interface).


### `app/core/reporting/dashboards.py`

Dashboard pages: one batch evaluation per request.

- class `DashCtx()`: 
  - `flags(self, ds: ReportDataset)`
  - `self_only(self)`
  - `dataset(self, key: str)`
- `visual_block(spec: VisualSpec, ds: ReportDataset, money: bool, people: bool, self_only: bool)`: 'money' / 'people' when the viewer may not see this visual, else None.
- `page_block(page: DashboardPage, ds: ReportDataset, money: bool, people: bool)`: 
- `specs_of(page: DashboardPage)`: 
- `visible_specs(dc: DashCtx)`: 
- `find_page(module: str, dashboards: list[DashboardDef], page_key: str)`: 
- `parse_filters(raw: Mapping[str, Any] \| None)`: 
- `build(db: Session, user, module: str, dash: DashboardDef, page: DashboardPage, body: Mapping[str, Any], *, ex…`: 
- `merge_fixed(raw: Mapping[str, str], *fixed: Mapping[str, str])`: Viewer filters AND fixed filters (same key = intersection). Second value is True
- `filters_for(dc: DashCtx, ds: ReportDataset, raw: Mapping[str, str])`: 
- `eval_visual(dc: DashCtx, spec: VisualSpec)`: 
- `evaluate(dc: DashCtx)`: 
- `records(dc: DashCtx, cap: int)`: All rows of the page dataset under the page filters and period (the
- _7 private name(s) not listed_

### `app/core/reporting/dates.py`

Date maths for reports. IST is a fixed offset, so tests (SQLite) and

- `fmt(d: date)`: 
- `to_ist(value: datetime \| None)`: 
- `ist_date(value: datetime \| date \| None)`: IST calendar date of a datetime (a plain date is returned as is).
- `today_ist()`: 
- `bounds(d_from: date, d_to: date)`: [d_from 00:00 IST, d_to + 1 day 00:00 IST) as UTC datetimes.
- `fy_label(start: date)`: 
- `bucket(d: date, kind: str)`: Start date of the bucket holding `d` (week = ISO, Monday; fy = April).
- `bucket_end(start: date, kind: str)`: Last day of the bucket starting at `start`.
- `bucket_label(start: date, kind: str)`: 
- `resolve(preset: str \| None, d_from: date \| None, d_to: date \| None, today: date \| None=None)`: (from, to, label). Explicit dates win; a preset names the range when
- `compare_range(kind: str, d_from: date, d_to: date)`: Previous period of equal length, or the same dates one year earlier.
- _2 private name(s) not listed_

### `app/core/reporting/engine.py`

The generic report engine: validation, filtering, grouping, measures,

- `people_denied(module: str, tab: str)`: 
- `money_denied(ds: ReportDataset, what: str)`: 
- class `Prepared()`: 
- `access_flags(user, module: str, tab: str, ds: ReportDataset \| None)`: 
- `module_label(module: str)`: 
- `all_filters(ds: ReportDataset)`: Declared filters plus one generic multi-select per plain dimension.
- `validate_filters(prep_user, ds: ReportDataset, module: str, tab: str, raw: Mapping[str, str], sees_money: boo…`: 
- `date_value_fn(ds: ReportDataset, date_field: str)`: 
- `select_rows(ds: ReportDataset, rows: list[dict], date_field: str, d_from: date \| None, d_to: date \| None, f…`: 
- `compute_measure(m: Measure, mmap: Mapping[str, Measure], rows: list[dict], _depth: int=0)`: 
- `compute_all(keys: list[str], mmap: Mapping[str, Measure], rows: list[dict])`: 
- `delta_pct(cur: Any, prev: Any)`: 
- `group_rows(rows: list[dict], dim: Dimension, dv)`: 
- `summarise(prep: Prepared, rows_cur: list[dict], rows_prev: list[dict] \| None, today_note: list[str])`: 
- `chosen_columns(ds: ReportDataset, requested: list[str] \| None, sees_money: bool, all_cols: bool=False)`: 
- `detail(prep: Prepared, rows: list[dict], page_size: int \| None, page: int)`: 
- `widen_window(ctx: ReportCtx)`: 
- `load_selected(prep: Prepared)`: (current rows, comparison rows or None, all loaded rows).
- `strip_composite(rep: ReportDef, res: ReportResult, keep: list[str], sees_money: bool, sees_people: bool)`: 
- `prepare(db: Session, user, module: str, rep: ReportDef, qp: Mapping[str, str], *, export: bool=False)`: Validate the request and build the context. Deny by default; the
- `filters_applied(prep: Prepared, loaded: list[dict])`: 
- `scope_label(user, module: str)`: 
- `period_block(prep: Prepared)`: 
- `run(prep: Prepared, *, export_all: bool=False)`: Run the prepared report at its level. `export_all` returns every
- `me_option(user)`: 
- `options(prep: Prepared, f: FilterDef, q: str)`: 
- _14 private name(s) not listed_

### `app/core/reporting/features.py`

Permission feature shared by every module's Reports tab.

- `management_feature()`: `<module>:reports.management:view` - explicit-only (never inherited from

### `app/core/reporting/pdf_safety.py`

ReportLab hardening, applied once by importing this module.


### `app/core/reporting/providers.py`

Modules that register reports. Each rollout adds one line here (no main.py edit).

- `load_providers()`: Import every provider once (lazily, on the first request).

### `app/core/reporting/registry.py`

Report framework definitions (design revision 2: datasets + reports).

- `token(value: Any)`: The string a filter / drill uses for a row value.
- class `Dimension()`: 
- class `Measure()`: 
- class `FilterDef()`: 
- class `DetailColumn()`: 
- class `DateField()`: 
- class `ReportDataset()`: 
- class `ReportChart()`: Declares a chart a composite report returns in `ReportResult.series`.
- class `ReportDef()`: 
- class `ReportCtx()`: 
- class `ReportKpi()`: One KPI chip of a composite result.
- class `ReportResult()`: What a composite returns. Rows have the same shape as pivot summary rows:
- class `VisualSpec()`: One card on a dashboard page (data, never hard-coded in the client).
- class `DashboardPage()`: 
- class `DashboardDef()`: 
- `register_dataset(ds: ReportDataset)`: 
- `get_dataset(module: str, key: str)`: 
- `register_report(defn: ReportDef)`: 
- `get_report(module: str, key: str)`: 
- `module_reports(module: str)`: 
- `register_dashboard(defn: DashboardDef)`: 
- `module_dashboards(module: str)`: 
- `unregister_module(module: str)`: Test helper: drop everything a module registered.

### `app/core/reporting/router.py`

Generic report endpoints, mounted once at /api/v1 (prefix /reports).

- `catalogue(module: str, user: User=Depends(get_current_user))`: 
- `run_dashboard(module: str, page: str, body: dict=Body(default_factory=dict), db: Session=Depends(get_db), use…`: 
- `export_dashboard(module: str, page: str, request: Request, visual: str \| None=Query(None), db: Session=Depen…`: 
- `run_report(module: str, report: str, request: Request, db: Session=Depends(get_db), user: User=Depends(get_cu…`: 
- `filter_options(module: str, report: str, filter_key: str, q: str=Query(''), db: Session=Depends(get_db), user…`: 
- `export_report(module: str, report: str, request: Request, db: Session=Depends(get_db), user: User=Depends(get…`: 
- _8 private name(s) not listed_

### `app/core/reporting/xlsx.py`

The designed report workbook (Summary, grouped summary, records, definitions).

- `argb(hex6: str)`: openpyxl cell colours need 8-digit ARGB (a bare RGB gets alpha 00 = invisible).
- `put(cell, value: Any)`: Write a value; text that could run as a formula is forced to a string.
- `safe_cell(value: Any)`: Neutralise spreadsheet formula injection for plain rows (ws.append / csv.writer).
- `safe_row(values)`: safe_cell over a whole row: ws.append(safe_row([...])) / writer.writerow(safe_row([...])).
- `safe_sheet_name(label: str, taken: set[str], suffix: str='')`: 
- `safe_filename(module_label: str, report_label: str, d_from: str \| None, d_to: str \| None)`: 
- `describe_lines(result: dict, meta: dict)`: 
- `build_workbook(parts: list[dict], meta: dict)`: parts: [{"label", "summary": result dict \| None, "detail": result dict \| None, "definitions": [(m…
- `build_dashboard_workbook(page_result: dict, specs: list[dict], records: dict \| None, meta: dict)`: page_result: dashboards.evaluate output. specs: [{id, kind, title, definition}] in page order
- _14 private name(s) not listed_

### `app/core/safe_errors.py`

Turn an unexpected exception into a real, safe API error.

- `internal_error(what: str, exc: BaseException, fix: str='Try again; if it keeps failing, tell IT the reference…`: 

### `app/core/sequential_id.py`

- `next_sequential_id(db: Session, *, prefix: str, column)`: Generate the next `{prefix}{NNNN}` id without ever colliding.

### `app/core/settings_framework.py`

Shared module settings framework (docs/MODULE_DETAILED_PLAN.md §27, §49).

- class `SettingSpec()`: 
- class `ModuleSettingsDef()`: 
- `register_module_settings(defn: ModuleSettingsDef)`: 
- `get_def(module: str)`: 
- `coerce(spec: SettingSpec, value: Any, db: Session \| None=None, *, app_key: str \| None=None)`: Validate and normalize one value for `spec`. Raises ValueError whose
- `get_setting(db: Session, module: str, key: str, branch_id: int \| None=None)`: branch row (per_plant specs only) → company-wide row → code default.
- `get_all(db: Session, module: str)`: 
- `save(db: Session, module: str, values: dict, user: User, branch_id: int \| None=None)`: Partial update. Validates every value and the module's cross-field
- `reset(db: Session, module: str, key: str, user: User, branch_id: int \| None=None)`: Delete the stored value so the code default (or, for a plant, the
- `can_edit_settings(user: User, module: str)`: Admin, or an explicit `<module>:settings:edit` grant. Deliberately not
- `settings_payload(db: Session, module: str, user: User)`: 
- `make_settings_router(module_key: str, *, app_access_dep: Callable \| None=None)`: GET/PUT /{module_key}/settings and POST /{module_key}/settings/reset/{key}.
- _17 private name(s) not listed_

### `app/core/sod_rules.py`

Segregation of Duties ruleset (SAP GRC Access Risk Analysis equivalent).

- class `SodRule()`: 
- `all_rule_permissions()`: 
- `conflicts_in(permissions: set[str])`: Rules violated by a set of concrete permission ids.
- `rule_out(r: SodRule)`: 

### `app/core/timeline.py`

One user action = one timeline entry.

- `compact_timeline(logs: list[Any], names: dict[int, str], newest_first: bool=False)`: `logs` are AuditLog rows in time order (either direction); `names` maps
- _4 private name(s) not listed_

### `app/core/validators.py`

Shared Pydantic field validators for format-checked string fields

- `validate_email_format(v: str \| None)`: 
- `validate_gst_format(v: str \| None)`: 
- `validate_financial_year_format(v: str \| None)`: 

### `app/core/visibility.py`

UI visibility: per role, WHAT a person sees on a screen.

- `register_visibility(module_key: str, tab_key: str, feature_key: str \| None=None, *, label: str, sections: tu…`: Declare what can be hidden on one tab (or feature):
- `catalog()`: What the Role editor renders (a copy: callers may not edit the catalogue).
- `clean_rules(value)`: Validate a role's visibility rules; drop empty ones and ones that change
- `effective(user)`: The restrictions that apply to `user`: only keys with at least one,
- `allowed_values(user, key: str, dropdown: str)`: Values `user` may pick in this dropdown, or None = no restriction.
- `section_hidden(user, key: str, section: str)`: 
- `filter_options(user, key: str, dropdown: str, rows: list, value_of=lambda r: r['code'])`: Keep only the dropdown rows `user` may pick.
- `ensure_option_given(user, key: str, dropdown: str, value)`: 422 when `value` is empty but `user`'s roles restrict this dropdown: an
- `ensure_option_allowed(user, key: str, dropdown: str, value)`: 422 when `value` is outside what `user`'s roles let them pick in this
- _13 private name(s) not listed_

