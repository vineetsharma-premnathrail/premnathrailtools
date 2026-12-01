---
doc_id: ERP-API-001
title: API guide: conventions, authentication, errors, idempotency, locking and record references
category: API
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers of the web portal, the Android app and integrations; security reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# API guide

## 1. Purpose and scope
The list of every endpoint, its access guards and its request and response models is generated from the route table: [API reference](../12-reference/api/README.md). This guide covers what the generated list cannot express: how a client signs in, which headers it sends, how errors look, how repeated and concurrent saves are handled, how record links work, limits, and how files move. Every statement was checked in the backend (`backend/app/main.py`, `backend/app/middleware/`, `backend/app/core/`, `backend/app/modules/main/routes/auth.py`) and in the web client (`frontend/src/lib/api.ts`). Examples use placeholders only.

The API serves first-party clients: the Next.js web portal (also inside Microsoft Teams) and the Android app. It is not a public integration API.

## 2. Base path, environments, documentation
| Item | Value |
|---|---|
| Base path | `/api/v1` (every router is mounted with this prefix in `main.py`) |
| Health | `GET /health` returns `{status, app, version, environment}`; `GET /` returns name, version and paths. Both are public. |
| Interactive docs | `/docs`, `/redoc`, `/openapi.json` exist **only when `environment` is not `production`**. In production they are switched off. |
| Production routing | The web server proxies same-origin `/api/*` to the backend, which listens only on the container's loopback address (`frontend/next.config.ts`, `Dockerfile`). Browsers talk to one origin. |
| Web client base URL | Build-time variable `NEXT_PUBLIC_API_URL`; default `http://localhost:8000/api/v1` in development, `/api/v1` in the container image |
| Client timeout | 10 seconds by default; uploads, exports and long actions set 120 to 600 seconds (`frontend/src/lib/api.ts`) |
| Compression | Replies of 2048 bytes or more are gzip-compressed |
| Time zone | Business dates and schedules use IST (`Asia/Kolkata`); timestamps are stored time-zone aware |

## 3. Authentication
Sign-in is Microsoft SSO ([ADR 0002](../11-decisions/0002-microsoft-sso.md); details in [Authentication and sessions](../04-security/authentication-and-sessions.md)). The API issues its own short-lived tokens after SSO.

| Credential | How it travels | Lifetime |
|---|---|---|
| `session_token` (access token, JWT) | HttpOnly cookie set by the sign-in callback; also accepted as `Authorization: Bearer <token>` | 15 minutes by default (`ACCESS_TOKEN_EXPIRE_MINUTES`; an organisation security setting can change it) |
| `refresh_token` (opaque, stored hashed in `user_sessions`) | HttpOnly cookie | 30 days sliding (`REFRESH_TOKEN_EXPIRE_DAYS`); rotated on every use, so each value works once |

Rules verified in `get_current_user` (`modules/main/routes/auth.py`):
1. The cookie is read first; if absent, the `Authorization: Bearer` header is used. The audit trail records which one (`web_app` or `bearer_token`).
2. Sign-in tokens carry a session id. In production a token **without** a session id is refused (`401`, "This token has no session"). Hand-made tokens therefore do not work in production; Bearer is for the Teams and Android sign-ins that obtain a real session.
3. Share-link and upload tokens are signed with the same key but are not sign-in tokens; they are refused here.
4. A revoked session (sign-out, admin revoke, deactivation, idle timeout) stops its access token at once.
5. Cookies are `SameSite=None; Secure` when `SECURE_COOKIES` is on (needed for the Teams frame), otherwise `Lax`.
6. Silent renewal: the web client calls `POST /api/v1/auth/refresh` once when a call returns `401`, then repeats the call. Inside Teams it falls back to a silent Teams sign-in. If renewal fails the client clears the session and opens `/login`.
7. Every request except the `/auth` routes is also subject to the **app password lock**: a locked session receives `423` with header `X-App-Lock` (state) until the user unlocks. The web client sends `X-User-Active: 1` only when the person is really using the page, so background polling does not count as activity.

Public paths (no token needed; `OWASPMiddleware.PUBLIC_PATHS`): `/`, `/health`, the docs paths (non-production), `/api/v1/auth/microsoft-login`, `/callback`, `/logout`, `/refresh`, `/teams-token`, `/teams-exchange`, `/me`, `/static/*`, `/api/v1/approvals/email` (Approve or Reject page opened from an approval email; a signed token in the link is the gate) and `/api/v1/crm/documents/<id>/shared-content` (signed share link). Every other `/api/` path without a cookie or Bearer header gets `401` ("Not authenticated. Missing or invalid token.").

Authorisation is separate: each route declares the permission it needs and the data scope it applies (deny by default). See [Permissions](../12-reference/permissions.md), [Permission matrix](../04-security/permission-matrix.md) and the [Code documentation guide](../06-setup-and-development/code-documentation-guide.md).

## 4. CSRF origin check
Cookies are sent by browsers on cross-site requests when `SameSite=None`. `CSRFOriginMiddleware` (`middleware/csrf.py`) therefore checks every `POST`, `PUT`, `PATCH` and `DELETE` to `/api/` that carries a `session_token` or `refresh_token` cookie:
- It takes `Origin` (or, if missing, the origin of `Referer`) and requires it to be in `ALLOWED_ORIGINS`, or to have the same host as the request's own `Host` or `X-Forwarded-Host`.
- A request with no `Origin` and no `Referer` (non-browser client) is let through. A request with no auth cookie (Bearer only) is not checked.
- `/api/v1/auth/callback` is exempt.
- A refused request gets `403` with: "Request blocked: it came from <origin>, which is not an allowed portal origin. If this is a legitimate portal URL, add it to ALLOWED_ORIGINS on the server."
- CORS (`CORSMiddleware`) allows the configured origins with credentials, methods `GET POST PUT PATCH DELETE OPTIONS`, request headers `Authorization`, `Content-Type`, `X-Requested-With`, `X-Record-Refs`, `X-Lock-Version`, `X-User-Active`, `Idempotency-Key`, and exposes `X-Reports-Skipped` and `Content-Disposition`. A request whose `Host` is not in `ALLOWED_HOSTS` is refused by the trusted-host check.

## 5. Request headers at a glance
| Header | Sent by | Purpose | Section |
|---|---|---|---|
| `Authorization: Bearer <token>` | Teams and Android clients; the web client also sends it when it holds a token | Sign-in token | 3 |
| `Content-Type` | all writes | Must be `application/json`, `multipart/form-data`, `application/x-www-form-urlencoded` or `text/plain` | 11 |
| `Idempotency-Key` | web client, on every `POST`, `PUT`, `PATCH` except `/auth/` | Replay a retried save instead of saving twice | 7 |
| `X-Lock-Version` | web client, on saves of a locked document | Detect a stale form | 8 |
| `X-Record-Refs: 1` | web client, always | Ask for signed `<key>_ref` values next to ids | 9 |
| `X-User-Active: 1` | web client, on real user activity | App lock idle timer | 3 |

## 6. Errors
Every error is JSON. The `detail` text is written for the person who sees it: it states the real reason and what to do. It never contains an exception name or raw database text.

| Shape | When | Example |
|---|---|---|
| `{"detail": "<sentence>"}` | Deliberate refusals (`HTTPException`) and translated database errors | "You don't have 'View' permission on <Module> > <Tab>. Ask an admin to add it to one of your roles (Organization > Role & Permissions)." |
| `{"detail": "<sentence>", "code": "<code>"}` | Machine-readable cases | `idempotency_in_progress`, `idempotency_replayed`, `stale_record` |
| `{"detail": "Validation error", "errors": [ ... ]}` | `422` from request validation | `errors` is the standard list with `loc`, `msg`, `type` |
| `{"detail": "<generic sentence ending with the error reference>", "error_id": "<uuid>"}` | Unexpected `500` | Support finds the stack trace by the reference in Organization > System Monitor > System errors |

Status codes used:

| Code | Meaning in this API |
|---|---|
| 200, 201 | Success. Saves replayed by the idempotency check return the first reply plus header `Idempotent-Replayed: true`. |
| 400 | Bad request: blocked pattern in URL, header or body ("Bad request."), bad `Idempotency-Key` format, bulk delete refused, SSRF-like value in a query parameter, business validation |
| 401 | No or invalid token, signed-out session, inactive user, silent refresh failed |
| 403 | No permission, record out of data scope, CSRF origin refused. The refusal is also written to the refused-request log (`permission_denials`, kept 90 days). |
| 404 | Record not found or not visible; also an invalid signed reference |
| 405 | Method not allowed; collection `DELETE` on the guarded collection paths |
| 409 | Conflict: stale save (`stale_record`), save still running (`idempotency_in_progress`), already saved (`idempotency_replayed`), duplicate pending approval and similar business conflicts |
| 413 | Request body larger than the limit for its type (section 11) |
| 415 | `Content-Type` missing or not on the allowed list |
| 422 | Validation error; a `NaN` or `Infinity` number; reused idempotency key for a different action |
| 423 | App password lock is active (header `X-App-Lock`) |
| 429 | Rate limit or temporary pause (section 12); header `Retry-After` in seconds |
| 500 | Unexpected error; body carries `error_id` |
| 503 | Database server not reachable; header `Retry-After: 30`; nothing was saved |

Database rule violations (text too long, duplicate value, missing required value, bad number or date, foreign key in use) are translated to plain sentences naming the field and the limit by `core/db_errors.py` (`describe_db_error`). Developers add new rules there, not in each route.

## 7. Idempotency (saves are never applied twice)
Implemented by `middleware/idempotency.py`; the web client side is `frontend/src/lib/idempotency.ts`.

1. The client sends `Idempotency-Key` (8 to 100 characters: letters, digits, `-`, `_`) on `POST`, `PUT`, `PATCH`. The `/api/v1/auth/` routes are skipped. A bad format returns `400`.
2. The key is stored per signed-in user (taken from the token), together with method and path. Another user can never replay it.
3. First request: the key is claimed as "in progress", the route runs, and a successful (`2xx`) JSON or text reply is stored for **24 hours**. Replies larger than 2 MB are not stored; a retry then gets `409 idempotency_replayed` ("This was already saved. Reload the page to see it.").
4. Same key again, first save finished: the stored reply is returned with `Idempotent-Replayed: true`.
5. Same key again while the first is running: `409 idempotency_in_progress`. The web client waits 1.5 seconds and asks again, up to 8 times.
6. A first attempt still "in progress" after 5 minutes is treated as dead and the retry runs.
7. Failed saves (`4xx`, `5xx`) and file replies (exports, downloads) free the key, so a corrected save works.
8. The same key used for a different method or path returns `422`.
9. Requests without the header behave as before (scripts, tests). If the table is missing the middleware fails open.
10. The web client derives the key from method, URL and data and remembers it in browser storage until the save gets a reply, so a page refresh in the middle of a save repeats the same key. It keeps the key after a network failure or a gateway reply (`408`, `502`, `503`, `504` without a `detail`).

## 8. Optimistic locking (stale form protection)
Implemented by `core/optimistic_lock.py`; client side `frontend/src/lib/lockVersion.ts`.

1. Seven document tables carry `lock_version`. Six are covered by the header check, selected by URL prefix: purchase orders (`/p2p/purchase-orders/`), production BOMs (`/production/boms/`), design BOMs (`/design/boms/`), journal entries (`/accounts/journal-entries/`), vendor invoices (`/accounts/vendor-invoices/`), HR employee records (`/hr/employees/`). Sales orders also have the column but are **not** in the path list (see Open points).
2. The client remembers the `lock_version` of every document it loaded and sends it as `X-Lock-Version` on `PUT`, `PATCH`, `POST`, `DELETE` to that document's URL.
3. If the stored version has moved on, the save is refused with `409` and `code: stale_record`: "This <purchase order> was changed by <name> at <time> after you opened it, so your save was not applied ... Reload the page to see the latest version, then re-apply your edits."
4. A version moved on by the same user (another tab) is not treated as someone else's change.
5. The database update itself is `... WHERE lock_version = <loaded>`, so two saves in the same instant cannot both win; the loser gets `409 stale_record` ("Someone else saved this record at the same moment ...").
6. A request without the header behaves as before.
7. To make a new document lockable: give the model `lock_version` with `version_id_col`, add its URL prefix to `LOCKED_PATHS` and a label to `_LABELS`.

## 9. Signed record references
Page URLs never carry a raw id (owner decision, memory "signed record links"; [ADR 0004](../11-decisions/0004-signed-document-share-links.md) covers share links, a related mechanism).

1. When a request carries `X-Record-Refs: 1`, `RecordRefMiddleware` adds `<key>_ref` beside every positive integer field named `id` or ending in `_id` in JSON replies, for example `{"id": 124, "id_ref": "<19 characters>", "org_id": 7, "org_id_ref": "..."}`. Lists of ids and boolean fields get none. Without the header the reply is unchanged.
2. A reference is 19 URL-safe characters: the id hidden with a mask plus an HMAC tag, both derived from `SECRET_KEY` (`core/record_ref.py`). Editing it produces an invalid reference. It is not tied to a user, so a link can be shared in Teams or email.
3. A reference proves only that the link was not edited. **It does not grant access.** Permission and data scope are checked on every API call.
4. The frontend opens `?id=<ref>` pages by calling `GET /api/v1/refs/{ref}` which returns `{"id": <number>}`. An invalid reference returns `404`: "This link is invalid. It was changed or copied incompletely. Open the record from its list, or ask the sender for the link again."
5. **API paths still take the raw numeric id** (for example `/crm/inquiries/{id}`). The references protect page links, not the API. The API relies on permission and data-scope checks, and on a per-account guard against id guessing (section 12).
6. Changing the `SECRET_KEY` invalidates every saved link.
7. Backend code that builds a page link must use `encode_ref`; the approval engine does this for its `url` templates.
8. Web helpers: `recordPath`, `recordHref`, `useRecordId`, `INVALID_LINK` in `frontend/src/lib/recordRef.ts`.

## 10. Pagination, filtering and sorting (as implemented)
There is **no common pagination envelope**. Conventions that exist today:

| Convention | Where | Detail |
|---|---|---|
| `skip` and `limit` query parameters | CRM lists (inquiries, tenders, activities, organizations), service requests, HR lists, several design, electrical and library lists | Offset paging. Defaults and caps differ per endpoint (for example inquiries default `limit` 200; some lists validate `ge=1, le=N` with N from 500 to 5000) |
| Plain array reply | Most lists | No `total`, no `next` link. Some modules return counts inside their own summary endpoints. |
| Full small lists | Pickers and masters | Return the whole (small) list; picker endpoints use a `limit` of 30 to 50 and a `q` search |
| Search | `search` or `q` query parameter | CRM uses word-prefix matching on the columns the list shows; a record number matches anywhere |
| Simple filters | Named query parameters such as `status`, `org_id` | One parameter per filter; no generic filter language |
| Default order | Code or id ascending for tables that show a code; some lists are explicitly latest first (CRM inquiries order by id descending) | Owner rule: tables with a code load ascending |
| Sorting parameter | None standard | `verify:` per endpoint |

Rules for new list endpoints: apply data scope, avoid per-row queries (batch lookups), set a maximum `limit`, give a deterministic order, and never write in a `GET`.

## 11. File upload and download
| Topic | Behaviour |
|---|---|
| Upload encoding | `multipart/form-data` for files. Every file format is allowed (owner decision 2026-11-12); the guard is on download. |
| Body limits | JSON and other non-multipart bodies: 512 KB (`413` "Request body too large."). Multipart: up to 10 GB at the API. The web proxy accepts up to 200 MB per request and waits up to 10 minutes. |
| Large files | Files above 20 MB do not pass through the API: the API opens a SharePoint upload session (for example `POST /crm/documents/upload-session`), the browser sends the file to the returned address in chunks without an Authorization header, and a "complete upload" call verifies and records it (`frontend/src/lib/largeUpload.ts`). |
| Storage | SharePoint; the database keeps a pointer. See [Data lifecycle and retention](../03-database/data-lifecycle-and-retention.md). |
| Download type | Decided from the file **extension**, never from the uploader's claim (`middleware/file_safety.py`). PDFs, pictures, audio and video show inline; web pages, scripts and code are served as plain text; Office and CAD files download; unknown types and programs are `application/octet-stream` with `attachment`. |
| Download headers | `Content-Security-Policy: default-src 'none'; sandbox` (not on PDFs), `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`; `Content-Disposition` is readable by the browser client |
| Generated documents | Business documents are managed **Word documents**: generated as `.docx`, "Save & Edit in Word" is the primary action, PDF is a secondary download. Example client calls: `GET /managed-documents/{entityType}/{entityId}/docx`, module routes such as `.../mom-docx` and `.../mom-pdf`. |
| Response type in clients | Download calls use `responseType: 'blob'` |
| Content-Type allowlist | A write with a body must send one of the four types in section 5, else `415` |
| JSON number guard | A bare `NaN` or `Infinity` in a JSON body is refused with `422` ("Send a normal finite number (for example 12.5)."); non-finite numbers would pass "greater than zero" checks |

## 12. Rate limits and abuse protection
Implemented in `middleware/owasp.py` with an in-memory store, or Redis when `REDIS_URL` is set (shared across workers; the in-memory store is per process).

| Bucket | Applies to | Limit |
|---|---|---|
| `sso` | sign-in, refresh, Teams token routes, `/auth/me` | 600 requests per 60 seconds per IP address; never IP-banned |
| `auth` | other `/auth` routes | 5 per 60 seconds |
| `write` | `POST`, `PUT`, `PATCH` | 40 per 60 seconds |
| `delete` | `DELETE` | 10 per 60 seconds |
| `default` | everything else (reads) | 200 per 60 seconds |

1. **Signed-in company users are exempt** from these per-IP limits, from violation counting and from IP bans. A company user is a request with a valid portal token (expiry ignored) whose email is in the company domain (`DOMAIN_EMAIL`). The reason is that the whole office shares one public IP address.
2. Without such a token a client that exceeds a limit gets `429` with `Retry-After` and the text "Too many requests from your network without a sign-in (limit N per 60 seconds). Wait 60 seconds and try again, or sign in with Microsoft first."
3. 10 violations (blocked patterns, method not allowed, bulk delete attempts, rate limit on write, delete or auth) ban the IP address for 10 minutes (`429`, `Retry-After: 600`). Sign-in routes and company users are not banned.
4. **Record guessing guard:** an account that gets `403` or `404` on 25 different record URLs (`/.../<number>`) within 5 minutes is paused for 10 minutes (`429`).
5. Blocked patterns: path traversal, script tags, SQL keywords and similar in URL, selected headers and small JSON bodies (`400` "Bad request."); private or loopback addresses in query parameters or forwarding headers (`400`).
6. Bulk delete is refused: id lists in the query (`400`) and `DELETE` on the collection paths ending in `projects`, `service-requests`, `organizations`, `inquiries`, `tenders`, `users`, `activities` (`405`).
7. The client IP is taken from `X-Forwarded-For` only when the direct peer is listed in `TRUSTED_PROXIES`.
8. `TRUSTED_LOCAL_DEV` (development only) exempts loopback addresses; it must never be set in production.
9. Slow requests over 5 seconds are logged. Every reply carries `X-Request-ID` and the security headers (HSTS, `X-Content-Type-Options`, referrer and permissions policies, restrictive content security policy, `Cache-Control: no-store` on `/api/`).

Middleware order, outside to inside: gzip, abuse protection and security headers, audit context (IP address, user agent, session id for the audit trail), request logging, trusted host, CORS, CSRF origin check, idempotency, optimistic lock, record references. Exception handlers turn errors into the shapes in section 6.

## 13. Versioning policy (proposed, not yet adopted)
Today there is one version, `/api/v1`, and no deprecation process. Because the clients are first-party (the web portal is deployed together with the API; the Android app is installed privately and may lag), the following is proposed for the owner to approve:
1. Additive changes (new endpoints, new optional fields, new optional query parameters) stay in `v1`.
2. A breaking change (removed or renamed field, changed meaning, stricter validation of existing input) needs a new prefix `/api/v2` for that area, with `v1` kept until the oldest supported Android build is retired.
3. Announce a deprecation in the release notes and with a `Deprecation` response header for at least two releases.
4. Never change the meaning of a status or `code` value; add a new one.
5. Keep `frontend/src/lib/api.ts` and the router prefix identical for every path in the same change.
6. The generated [API reference](../12-reference/api/README.md) is the contract snapshot; a diff of it between releases is the change list.

## 14. Example requests (placeholders only)
`PORTAL_URL` is the portal address and `TOKEN` a valid sign-in token. Never put real values in documents or scripts.

Read a list with paging and search:

```bash
curl -sS "$PORTAL_URL/api/v1/crm/inquiries?search=<text>&skip=0&limit=50" \
  -H "Authorization: Bearer $TOKEN" -H "X-Record-Refs: 1"
```

Resolve a signed link from a page URL:

```bash
curl -sS "$PORTAL_URL/api/v1/refs/<reference>" -H "Authorization: Bearer $TOKEN"
# {"id": 124}
```

Save with a retry-safe key (repeat the same call with the same key after a timeout):

```bash
curl -sS -X POST "$PORTAL_URL/api/v1/<module>/<resource>" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "Idempotency-Key: <8-100 letters, digits, - or _>" \
  -d '{"<field>": "<value>"}'
```

Edit a locked document (use the `lock_version` from the last read):

```bash
curl -sS -X PUT "$PORTAL_URL/api/v1/p2p/purchase-orders/<id>" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -H "X-Lock-Version: <number>" -d '{"<field>": "<value>"}'
# 409 {"detail": "This purchase order was changed by ...", "code": "stale_record"}
```

Typical error replies:

```json
{"detail": "You don't have 'View' permission on <Module> > <Tab>. Ask an admin to add it to one of your roles (Organization > Role & Permissions)."}
{"detail": "Validation error", "errors": [{"loc": ["body", "<field>"], "msg": "<reason>", "type": "<type>"}]}
{"detail": "Something went wrong on the server ... report this error reference to support: <uuid>.", "error_id": "<uuid>"}
```

Note: in production a hand-made token has no session and is refused (section 3). Use the portal sign-in for real calls, and `/docs` on a non-production environment to try endpoints.

## Open points
- verify: whether any list endpoint accepts a sort parameter (none found in the endpoints read).
- verify: the exact upload-session and complete-upload routes per module (CRM documents and CRM library were read; others not).
- Code or docs gap: the `core/optimistic_lock.py` docstring says sales orders are covered, but `LOCKED_PATHS` has no sales order path although `sales_orders.lock_version` exists. Decide whether to add it.
- Decision needed: approve or change the versioning policy in section 13.
- verify: `Deprecation` header and a deprecation process are proposals; nothing implements them.
- verify: Android app and Teams exact sign-in sequence (this guide covers the token rules, not the Teams exchange steps; see [Teams](../05-integration/teams.md)).
- verify: whether production runs with Redis (`REDIS_URL`); without it the abuse counters are per process and reset on restart.
- Security note for the owner: API paths accept raw ids; protection rests on permission, data scope and the guessing guard, not on the signed references.

## Related documents
- [API reference (generated)](../12-reference/api/README.md) · [Permissions (generated)](../12-reference/permissions.md) · [Configuration (generated)](../12-reference/configuration.md)
- [Authentication and sessions](../04-security/authentication-and-sessions.md) · [Security](../04-security/security.md) · [Threat model](../04-security/threat-model.md)
- [Database design](../03-database/schema.md) · [Data lifecycle and retention](../03-database/data-lifecycle-and-retention.md)
