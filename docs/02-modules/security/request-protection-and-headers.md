---
doc_id: ERP-MOD-SEC-010
title: Security - Request protection and response headers
category: Module
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Administrators, developers, security reviewers, support staff
last_verified: 2026-12-07
review_cycle: Monthly
source_commit: 3cdd5ead plus uncommitted working-tree changes
sources: backend/app/main.py, backend/app/middleware/owasp.py, backend/app/middleware/rate_store.py, backend/app/middleware/csrf.py, backend/app/middleware/idempotency.py, backend/app/middleware/file_safety.py, backend/app/middleware/log_redaction.py, backend/app/middleware/record_refs.py, backend/app/middleware/error_handler.py, backend/app/core/safe_errors.py, backend/app/core/db_errors.py, backend/app/core/optimistic_lock.py, backend/app/core/import_limits.py, backend/app/core/file_headers.py, backend/app/core/config.py, frontend/src/lib/api.ts, frontend/src/lib/idempotency.ts
---

# Security - Request protection and response headers

This document describes every control that the backend applies to an HTTP request or response before or after a route runs: the OWASP-style request filter, rate limiting and temporary bans, the origin check against cross-site form posts, the response security headers, the save-retry protection (Idempotency-Key), the stale-save protection (optimistic lock), file-response hardening, upload size guards, log redaction and the error handlers. Each control is described with its limits, because several of them have deliberate exemptions.

Sign-in, tokens, sessions and the application lock are in [authentication-and-sessions.md](authentication-and-sessions.md). Roles and permission checks are in [role-model-and-permissions.md](role-model-and-permissions.md). The audit trail, which is fed by the request context middleware, is in [audit-trail.md](audit-trail.md). The settings screens and device-app pages are in [security-settings-and-device-apps.md](security-settings-and-device-apps.md). Signed record references are described here only as middleware; their design is in [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md).

Generated references: [permissions](../../03-reference/permissions.md), [configuration names](../../03-reference/configuration.md), [middleware code reference](../../03-reference/code/backend-platform-middleware.md).

## 1. Place in the system

These controls apply to every route of the single backend application. They are registered once in `backend/app/main.py` and need no per-route code, except where a route calls a helper itself (upload guards, `internal_error`, `file_headers`). A request passes through the middleware stack, then the route and its permission checks, and the response passes back through the same stack.

## 2. Middleware stack and order

Starlette runs the middleware added last first. The order below is from the outermost layer (sees the request first) to the innermost layer (closest to the route). The order matters: the OWASP filter runs before the CORS layer, so it contains its own exemption for preflight requests.

| Position | Middleware | Registered at | Purpose |
|---|---|---|---|
| 1 (outermost) | `GZipMiddleware`, minimum size 2048 bytes | `backend/app/main.py:611` | Compresses large replies. Added last so every other layer sees the plain body |
| 2 | `OWASPMiddleware` | `backend/app/main.py:605` | Request filter, rate limit, ban, security headers (section 3 to 8) |
| 3 | `AuditContextMiddleware` | `backend/app/main.py:601` | Request-scoped IP, user agent and user for the audit trail ([audit-trail.md](audit-trail.md)) |
| 4 | `LoggingMiddleware` | `backend/app/main.py:597` | Logs method and path at the start and the status at the end of each request, with `request.client.host` as `ip` (`backend/app/middleware/error_handler.py:144`, `backend/app/middleware/error_handler.py:145`, `backend/app/middleware/error_handler.py:152`) |
| 5 | `TrustedHostMiddleware` | `backend/app/main.py:591` | Accepts only hosts listed in `ALLOWED_HOSTS` (`backend/app/main.py:593`) |
| 6 | `CORSMiddleware` | `backend/app/main.py:581` | Cross-origin policy (section 9) |
| 7 | `CSRFOriginMiddleware` | `backend/app/main.py:578` | Origin check for cookie-authenticated writes (section 10) |
| 8 | `IdempotencyMiddleware` | `backend/app/main.py:574` | Replays a retried save (section 11) |
| 9 | `OptimisticLockMiddleware` | `backend/app/main.py:569` | Carries the `X-Lock-Version` target to the save (section 12) |
| 10 (innermost) | `RecordRefMiddleware` | `backend/app/main.py:565` | Adds signed record references to JSON replies (section 13) |

After the stack are the exception handlers (`setup_error_handlers`, `setup_lock_handlers`) at `backend/app/main.py:614`, and the static mount at `backend/app/main.py:620`.

The interactive API documentation (`/docs`, `/redoc`, `/openapi.json`) is switched off when the `environment` setting equals `production`, and served otherwise (`backend/app/main.py:554`, `backend/app/main.py:555`, `backend/app/main.py:556`). The default of `environment` in code is `development` (`backend/app/core/config.py:32`).

## 3. The OWASP request filter

`OWASPMiddleware` answers some requests itself and lets the others through. The checks run in the sequence below. The first check that fires ends the request. Every response of this middleware, including the ones it answers itself, receives the security headers of section 6 (`backend/app/middleware/owasp.py:437`, `backend/app/middleware/owasp.py:440`, `backend/app/middleware/owasp.py:442`).

### 3.1 Check sequence

| Step | Check | Applies to | Result | Source |
|---|---|---|---|---|
| 0 | CORS preflight bypass: `OPTIONS` requests go straight on | All `OPTIONS` | Passed to the next layer, and no security headers are added to the reply | `backend/app/middleware/owasp.py:455`, `backend/app/middleware/owasp.py:456`, `backend/app/middleware/owasp.py:440` |
| 1 | IP ban | Not a company user, path not a sign-in path, IP banned | 429 | `backend/app/middleware/owasp.py:464` |
| 2 | Account pause (record-ID guessing) | `/api/` paths of a signed-in account that is paused | 429 | `backend/app/middleware/owasp.py:477`, `backend/app/middleware/owasp.py:478` |
| 3 | Authentication pre-check | `/api/` paths that are not public | 401 when neither a Bearer header nor a `session_token` cookie is present | `backend/app/middleware/owasp.py:493`, `backend/app/middleware/owasp.py:503`, `backend/app/middleware/owasp.py:514` |
| 4 | HTTP method allowlist | All | 405 | `backend/app/middleware/owasp.py:517`, `backend/app/middleware/owasp.py:520` |
| 5 | Bulk delete block | `DELETE` | 400 or 405 | `backend/app/middleware/owasp.py:523` to `backend/app/middleware/owasp.py:541` |
| 6 | Injection patterns in URL and query | All | 400 | `backend/app/middleware/owasp.py:546` to `backend/app/middleware/owasp.py:555` |
| 7 | Injection patterns in four headers | All | 400 | `backend/app/middleware/owasp.py:558` to `backend/app/middleware/owasp.py:563` |
| 8 | NaN or Infinity in a JSON body | `POST`, `PUT`, `PATCH` on `/api/` that are not form posts | 422 | `backend/app/middleware/owasp.py:572` to `backend/app/middleware/owasp.py:591` |
| 9 | SQL patterns in a JSON body | `POST`, `PATCH`, `DELETE` on `/api/` with `application/json` | 400 | `backend/app/middleware/owasp.py:594` to `backend/app/middleware/owasp.py:611` |
| 10 | SSRF patterns in query values and two headers | All | 400 | `backend/app/middleware/owasp.py:614` to `backend/app/middleware/owasp.py:625` |
| 11 | Body size | Any request with `Content-Length`. The limit is 2 MB for a path under `/iclock/` (biometric machines), otherwise 10 GB for a multipart body and 512 KB for anything else | 413, or 400 when `Content-Length` is not a number | `backend/app/middleware/owasp.py:628` to `backend/app/middleware/owasp.py:641` |
| 12 | Content-Type allowlist | `POST`, `PATCH`, `PUT` with a non-zero `Content-Length`, except under `/iclock/` | 415 | `backend/app/middleware/owasp.py:644` to `backend/app/middleware/owasp.py:655` |
| 13 | Rate limit | Not a company user | 429 | `backend/app/middleware/owasp.py:658` to `backend/app/middleware/owasp.py:674` |
| 14 | Route runs; after the reply the filter counts record denials, path scans, logs errors and slow requests, and sets `X-Request-ID` | All | Reply unchanged | `backend/app/middleware/owasp.py:677` to `backend/app/middleware/owasp.py:716` |

Steps 6, 7, 9 and 10 return the same body, `{"detail": "Bad request."}`, so a caller is not told which pattern matched. Each also records a violation (section 4.4) and writes a warning to the server log without the signed-link token (`backend/app/middleware/owasp.py:553`, `backend/app/middleware/owasp.py:555`).

### 3.2 Messages and status codes

| Situation | Status | Exact body or header | Source |
|---|---|---|---|
| Banned IP | 429, header `Retry-After: 600` | "Requests from your network are paused for up to 10 minutes after repeated blocked requests. Signing in again with Microsoft works right away and lifts this for you; if it keeps happening, ask the portal admin to check the security log." (the number is `BAN_DURATION_SECONDS // 60`) | `backend/app/middleware/owasp.py:466` to `backend/app/middleware/owasp.py:473` |
| Account paused | 429, header `Retry-After: 600` | "Your access is paused for 10 minutes: this account opened 25 different records it has no access to (or that don't exist) within 5 minutes, which looks like record IDs being guessed. If you were following broken or old links, wait and try again; if it keeps happening, ask an admin to check your role's access in Organization › Role & Permissions." (numbers come from the constants of section 4.3) | `backend/app/middleware/owasp.py:480` to `backend/app/middleware/owasp.py:489` |
| No token on a protected API path | 401 | "Not authenticated. Missing or invalid token." | `backend/app/middleware/owasp.py:514` |
| Method not in the allowlist | 405 | "Method not allowed." | `backend/app/middleware/owasp.py:520` |
| `DELETE` query looks like an ID list | 400 | "Bulk delete is not allowed. Delete one record at a time." | `backend/app/middleware/owasp.py:533` |
| `DELETE` on a collection path | 405 | "Bulk delete is not allowed." | `backend/app/middleware/owasp.py:541` |
| Injection, SQL or SSRF pattern | 400 | "Bad request." | `backend/app/middleware/owasp.py:555`, `backend/app/middleware/owasp.py:563`, `backend/app/middleware/owasp.py:609`, `backend/app/middleware/owasp.py:618`, `backend/app/middleware/owasp.py:625` |
| NaN or Infinity in a JSON body | 422 | "A number in this request is NaN or Infinity, which is not a valid quantity or amount. Send a normal finite number (for example 12.5)." | `backend/app/middleware/owasp.py:587` to `backend/app/middleware/owasp.py:589` |
| `Content-Length` not a number | 400 | "Bad request." | `backend/app/middleware/owasp.py:633` |
| Body over the limit | 413 | "Request body too large." | `backend/app/middleware/owasp.py:641` |
| No Content-Type on a write with a body | 415 | "Content-Type header required." | `backend/app/middleware/owasp.py:652` |
| Content-Type not allowed | 415 | "Content-Type '<type>' not allowed." | `backend/app/middleware/owasp.py:655` |
| Rate limit | 429, header `Retry-After` equal to the bucket window | "Too many requests from your network without a sign-in (limit N per W seconds). Wait W seconds and try again, or sign in with Microsoft first." | `backend/app/middleware/owasp.py:666` to `backend/app/middleware/owasp.py:673` |

### 3.3 Public paths and the authentication pre-check

The pre-check at step 3 only tests that a Bearer header or a `session_token` cookie is present. It does not validate the token; the route's own dependency does that and answers 401 (`backend/app/middleware/owasp.py:500` to `backend/app/middleware/owasp.py:503`). Its purpose is to reject anonymous calls early and cheaply.

These `/api/` paths skip the pre-check (`backend/app/middleware/owasp.py:170` to `backend/app/middleware/owasp.py:196`):

| Path | Reason in the code |
|---|---|
| `/`, `/health`, `/docs`, `/redoc`, `/openapi.json` | Service and documentation paths |
| `/api/v1/auth/microsoft-login`, `/api/v1/auth/callback`, `/api/v1/auth/logout`, `/api/v1/auth/refresh`, `/api/v1/auth/teams-token`, `/api/v1/auth/teams-exchange` | Sign-in, sign-out and refresh cannot carry a session |
| `/api/v1/auth/me` | A signed-out browser calls it on every protected page to check status; it must not count toward an IP ban. The route still answers 401 itself |
| `/api/v1/approvals/email` | Approve and Reject page opened from an approval email. The signed token in the query or form is the gate (see [approval-email-and-delegation.md](approval-email-and-delegation.md)) |
| Prefix `/static/` | Public assets such as the logo embedded in emails |
| Exact pattern `/api/v1/crm/documents/<digits>/shared-content` | Signed share links of Technical Offer Request emails. Matched by an exact regular expression, never by prefix; the route's signed-token check is the real gate |

### 3.4 Injection, SQL and SSRF patterns

These are signature filters, not a complete defence. Parameterised queries and output encoding in the application remain the primary protection.

- URL and query pattern list. The full URL is percent-decoded before matching. The list covers path traversal (`../` and encoded forms), `<script`, `javascript:`, `vbscript:`, `data:text/html`, inline event-handler attributes, SQL phrases such as `union select`, `drop table`, `insert into`, `delete from`, `update ... set`, `information_schema`, `pg_sleep`, shell separators followed by `rm`, `curl`, `bash` and similar, template markers (`{{ }}`, `${ }`, `<%= %>`), NoSQL operator names (`$where`, `$gt` and others), time-delay functions, hexadecimal literals of four or more digits, `char(`, `load_file(`, `into outfile` and `into dumpfile` (`backend/app/middleware/owasp.py:121` to `backend/app/middleware/owasp.py:139`).
- For the approval-email path the `t=` token value is removed from the scanned text first, because a random base64 token can match a pattern such as a hexadecimal literal (`backend/app/middleware/owasp.py:547` to `backend/app/middleware/owasp.py:550`).
- Four request headers are scanned with the same pattern list: `User-Agent`, `Referer`, `X-Forwarded-Host`, `X-Original-URL` (`backend/app/middleware/owasp.py:558`).
- JSON body SQL list: `union select`, `drop table/database/schema`, `insert into`, `delete from`, `truncate table`, `alter table`, `create table/user/database`, `exec(`, `xp_cmdshell`, `sp_executesql`, `information_schema`, `pg_sleep`, `pg_tables`, `sys.tables`, `load_file(`, `into outfile/dumpfile` and time-delay functions (`backend/app/middleware/owasp.py:142` to `backend/app/middleware/owasp.py:151`). The body is read only when `Content-Length` is greater than 0 and not more than 64 KB (`backend/app/middleware/owasp.py:602`). The match is on the whole body text, so a legitimate text that contains one of these phrases (for example a remark that includes "delete from x") is refused with "Bad request.".
- SSRF check: a query-parameter value that starts with `http://` or `https://` and whose host is in a private range is refused. The ranges are the private, loopback, link-local and shared-address ranges listed in `PRIVATE_RANGES`; the host names refused are the local host name, the cloud metadata host name, and names ending `.local` or `.internal` (`backend/app/middleware/owasp.py:156` to `backend/app/middleware/owasp.py:165`, `backend/app/middleware/owasp.py:357` to `backend/app/middleware/owasp.py:377`). The same test is applied to the `X-Forwarded-For` and `X-Real-IP` headers (`backend/app/middleware/owasp.py:620`).

### 3.5 Bulk delete protection

A `DELETE` whose query string contains `ids=`, `id_list=`, `delete_ids=` or a bracketed list of two numbers is refused (`backend/app/middleware/owasp.py:70`, `backend/app/middleware/owasp.py:525`). A `DELETE` whose path ends with one of `projects`, `service-requests`, `organizations`, `inquiries`, `tenders`, `users`, `activities` is refused, because without an identifier it would address the whole collection (`backend/app/middleware/owasp.py:208` to `backend/app/middleware/owasp.py:211`, `backend/app/middleware/owasp.py:535`). Both refusals record a violation.

### 3.6 Non-finite numbers

Python's JSON parser accepts `NaN` and `Infinity`, and a comparison such as `NaN <= 0` is false, so such a quantity would pass every "must be greater than zero" rule. The filter therefore parses every non-form `POST`, `PUT` or `PATCH` body of up to 512 KB when the raw text contains `NaN`, `Infinity` or an exponent of three or more digits, and refuses real non-finite tokens. A word `NaN` inside a string is accepted. Invalid JSON is left to the route's own parser (`backend/app/middleware/owasp.py:94` to `backend/app/middleware/owasp.py:110`, `backend/app/middleware/owasp.py:572` to `backend/app/middleware/owasp.py:591`).

### 3.7 Body size and Content-Type

| Rule | Value | Source |
|---|---|---|
| Maximum JSON (non-multipart) body | 512 KB (`MAX_JSON_BYTES`) | `backend/app/middleware/owasp.py:88` |
| Maximum body under `/iclock/` (biometric machine requests; a first upload can hold every punch stored in the machine) | 2 MB (`MAX_DEVICE_BYTES`), the same cap the route applies to one batch | `backend/app/middleware/owasp.py:91`, `:635` |
| Maximum multipart body | 10 GB (`MAX_BODY_BYTES`) | `backend/app/middleware/owasp.py:87`, `backend/app/middleware/owasp.py:638` |
| Allowed Content-Type for `POST`, `PATCH`, `PUT` with a body | `application/json`, `multipart/form-data`, `application/x-www-form-urlencoded`, `text/plain` | `backend/app/middleware/owasp.py:199` to `backend/app/middleware/owasp.py:204` |
| Content-Type check under `/iclock/` | Skipped, so a machine's command reply (`application/octet-stream`) is not refused with 415 | `backend/app/middleware/owasp.py:645` to `:648` |
| Allowed HTTP methods | `GET`, `POST`, `PATCH`, `DELETE`, `PUT`, `OPTIONS`, `HEAD` | `backend/app/middleware/owasp.py:113` |
| Slow request threshold, logged only | 5000 ms | `backend/app/middleware/owasp.py:116`, `backend/app/middleware/owasp.py:710` |

The size and Content-Type checks read the `Content-Length` header. A request that has no `Content-Length` (a chunked body) is not measured by steps 11 and 12 (`backend/app/middleware/owasp.py:628`, `backend/app/middleware/owasp.py:644`). Specific upload routes add their own limits (section 15).

## 4. Rate limiting, bans and exemptions

### 4.1 Buckets

Counters are kept per bucket and per client IP, in a sliding window of 60 seconds (`backend/app/middleware/owasp.py:53` to `backend/app/middleware/owasp.py:67`, `backend/app/middleware/owasp.py:332`).

| Bucket | Limit per 60 s | Which requests | Source |
|---|---|---|---|
| `sso` | 600 | The sign-in, refresh and session-check paths listed in `SSO_PATHS`, which also holds the `/auth/me` status check | `backend/app/middleware/owasp.py:244` to `backend/app/middleware/owasp.py:253`, `backend/app/middleware/owasp.py:315` |
| `auth` | 5 | Any other path that contains the text `/auth`, except `/api/v1/auth/me`, `/api/v1/auth/logout`, `/api/v1/auth/callback` | `backend/app/middleware/owasp.py:314`, `backend/app/middleware/owasp.py:319` |
| `delete` | 10 | `DELETE` | `backend/app/middleware/owasp.py:321` |
| `write` | 40 | `POST`, `PATCH`, `PUT` | `backend/app/middleware/owasp.py:323` |
| `device` | 600 | Any path under `/iclock/` (biometric machines: two to five machines share the office address, and after a network outage each re-sends its stored punches every few seconds, which the `write` limit would cut off) | `backend/app/middleware/owasp.py:65`, `:317` |
| `default` | 200 | Everything else | `backend/app/middleware/owasp.py:325` |

### 4.2 Who is exempt

| Exemption | Effect | Source |
|---|---|---|
| Company user: the request carries a portal token signed by this server, with a session id (`sid`), no purpose claim, that expired not more than 3600 seconds ago, and whose email ends with the company domain | No rate limit, no violation count, no IP ban check, no 404 scan count | `backend/app/middleware/owasp.py:263` to `backend/app/middleware/owasp.py:300` |
| Sign-in paths (`SSO_PATHS`) | Never blocked by an IP ban; only the flood guard of 600 per 60 seconds applies | `backend/app/middleware/owasp.py:464`, `backend/app/middleware/owasp.py:242` to `backend/app/middleware/owasp.py:253` |
| Local development: `TRUSTED_LOCAL_DEV` true and the client address is a loopback address (`_LOCAL_DEV_EXEMPT_IPS`) | No rate limit, no violation, no ban, no scan count | `backend/app/middleware/owasp.py:350` to `backend/app/middleware/owasp.py:354` |

The company domain is read from `DOMAIN_EMAIL`; when that variable is empty the filter uses the company domain default written in `_company_domain` (`backend/app/middleware/owasp.py:256` to `backend/app/middleware/owasp.py:257`). The whole office shares one public address, which is why a per-IP limit is not applied to recognised staff (`backend/app/middleware/owasp.py:290` to `backend/app/middleware/owasp.py:295`). The exemption identifies the sender from a token whose signature is checked with the server's key, not from a claimed header (`backend/app/middleware/owasp.py:266` to `backend/app/middleware/owasp.py:276`). `TRUSTED_LOCAL_DEV` is false by default and the code comment says it must never be set in production (`backend/app/core/config.py:50` to `backend/app/core/config.py:57`).

### 4.3 Client address and trusted proxies

The client IP is the direct peer address, unless that peer is listed in `TRUSTED_PROXIES`. For a listed peer the filter reads `X-Forwarded-For` from the right, skips entries that are themselves trusted proxies, and uses the first remaining entry. An entry that is not a valid IP ends the walk and the direct address is used. `TRUSTED_PROXIES` is empty by default, so `X-Forwarded-For` is ignored unless it is configured (`backend/app/middleware/owasp.py:218` to `backend/app/middleware/owasp.py:239`, `backend/app/core/config.py:44` to `backend/app/core/config.py:48`, `backend/app/core/config.py:111` to `backend/app/core/config.py:112`).

### 4.4 Violations, bans and detection constants

| Constant | Value | Meaning | Source |
|---|---|---|---|
| `BAN_THRESHOLD` | 10 | Violations inside the ban window that cause a ban | `backend/app/middleware/owasp.py:73` |
| `BAN_DURATION_SECONDS` | 600 | Ban length and also the window in which violations are counted | `backend/app/middleware/owasp.py:74`, `backend/app/middleware/rate_store.py:47` |
| `OBJECT_DENIAL_LIMIT` | 25 | Different records answered 403 or 404 within the window that pause one account | `backend/app/middleware/owasp.py:81` |
| `OBJECT_DENIAL_WINDOW` | 300 s | Window for that count | `backend/app/middleware/owasp.py:82` |
| `OBJECT_PAUSE_SECONDS` | 600 | Length of the account pause | `backend/app/middleware/owasp.py:83` |
| Path scan limit | 30 | Answers of 404 within 60 s on `/api/` for the same IP; from the 30th on, each further 404 records one violation | `backend/app/middleware/owasp.py:384`, `backend/app/middleware/owasp.py:697` to `backend/app/middleware/owasp.py:700` |
| `EXEMPT_TOKEN_MAX_AGE_SECONDS` | 3600 | How long a lapsed portal token still identifies a company user | `backend/app/middleware/owasp.py:263` |

What counts as a violation: a disallowed method, a blocked bulk delete, an injection, SQL or SSRF match, and a path-scan detection each record one. A rate-limit hit records one, except that hits in the `sso`, `default` and `device` buckets are recorded as trusted, which means not counted, because plain reads over the limit and signed-out tabs must not get the shared IP banned (`backend/app/middleware/owasp.py:335` to `backend/app/middleware/owasp.py:341`, `backend/app/middleware/owasp.py:661` to `backend/app/middleware/owasp.py:664`). A missing token (401 from the pre-check) is deliberately not counted (`backend/app/middleware/owasp.py:508` to `backend/app/middleware/owasp.py:514`).

Record-ID guessing. After the route has answered, a 403 or 404 on a path that contains a numeric segment (`/<digits>` followed by `/` or the end) is counted against the signed-in account, once per distinct record path. At 25 distinct records within 300 seconds the account is paused for 600 seconds (`backend/app/middleware/owasp.py:84`, `backend/app/middleware/owasp.py:682` to `backend/app/middleware/owasp.py:694`). The pause key is built from the `sub` or `email` claim of a recent portal token, never from the shared IP (`backend/app/middleware/owasp.py:303` to `backend/app/middleware/owasp.py:310`). Signed record links (see [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md)) make page URLs carry references rather than numeric ids, but the API paths that the check watches still contain numeric ids.

### 4.5 The rate store

| Aspect | Behaviour | Source |
|---|---|---|
| Selection | If the environment variable `REDIS_URL` is set and Redis answers a ping, a Redis store is used. If it is unset or Redis fails at start, an in-memory store is used and a warning is logged | `backend/app/middleware/rate_store.py:141` to `backend/app/middleware/rate_store.py:150`, `backend/app/middleware/rate_store.py:93` |
| In-memory store | Per process only; counters are lost on restart and are not shared between workers or instances | `backend/app/middleware/rate_store.py:7`, `backend/app/middleware/rate_store.py:29` to `backend/app/middleware/rate_store.py:35` |
| Redis store | Sorted sets per key with the prefixes `rl:`, `viol:`, `ban:`, `scan:`, `distinct:`; socket timeout 1 second | `backend/app/middleware/rate_store.py:92`, `backend/app/middleware/rate_store.py:97`, `backend/app/middleware/rate_store.py:108`, `backend/app/middleware/rate_store.py:115`, `backend/app/middleware/rate_store.py:123`, `backend/app/middleware/rate_store.py:131` |
| Test accessor | `get_rate_store()` and `InMemoryRateStore.reset()` exist for tests | `backend/app/middleware/owasp.py:45`, `backend/app/middleware/rate_store.py:78` |

## 5. Request identifier and logging

Each request handled past the OPTIONS bypass gets an eight-character identifier (`backend/app/middleware/owasp.py:458`), which is written into the filter's log lines. It is returned as the `X-Request-ID` response header only when the request reaches the route and the reply comes back through the filter (`backend/app/middleware/owasp.py:714`); the filter's own early answers (401, 400, 405, 413, 415, 422 and 429) carry no `X-Request-ID`. Responses with status 400 or above are logged as warnings, and 500 or above as critical (`backend/app/middleware/owasp.py:703` to `backend/app/middleware/owasp.py:708`). Ban events log at critical level (`backend/app/middleware/owasp.py:340`).

## 6. Response security headers

`_apply_security_headers` sets these headers on every response of the filter except replies to `OPTIONS` (`backend/app/middleware/owasp.py:394` to `backend/app/middleware/owasp.py:434`, `backend/app/middleware/owasp.py:440`).

| Header | Value | Source |
|---|---|---|
| `X-Content-Type-Options` | `nosniff` | `backend/app/middleware/owasp.py:402` |
| `X-XSS-Protection` | `1; mode=block` | `backend/app/middleware/owasp.py:403` |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload`, sent whatever scheme the backend sees | `backend/app/middleware/owasp.py:391`, `backend/app/middleware/owasp.py:404` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | `backend/app/middleware/owasp.py:405` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=(), accelerometer=(), gyroscope=()` | `backend/app/middleware/owasp.py:406` to `backend/app/middleware/owasp.py:409` |
| `Cross-Origin-Opener-Policy` | `same-origin` | `backend/app/middleware/owasp.py:428` |
| `Cross-Origin-Resource-Policy` | `cross-origin` | `backend/app/middleware/owasp.py:429` |
| `Content-Security-Policy` | Depends on the path, see below | `backend/app/middleware/owasp.py:411` to `backend/app/middleware/owasp.py:426` |
| `Cache-Control`, `Pragma` | `no-store, no-cache, must-revalidate, private` and `no-cache`, on `/api/` replies and on the approval-email page | `backend/app/middleware/owasp.py:413`, `backend/app/middleware/owasp.py:414`, `backend/app/middleware/owasp.py:423`, `backend/app/middleware/owasp.py:424` |
| Removed | `server`, `x-powered-by`, `x-aspnet-version`, `x-aspnetmvc-version` | `backend/app/middleware/owasp.py:432` to `backend/app/middleware/owasp.py:434` |

Content-Security-Policy by path:

| Path | Policy | Source |
|---|---|---|
| `/api/v1/approvals/email` when the route already set its own policy | The route's policy is kept (inline styles, own form only), with no-store cache headers added | `backend/app/middleware/owasp.py:411` to `backend/app/middleware/owasp.py:414` |
| Any other `/api/` path, JSON reply | `default-src 'none'` | `backend/app/middleware/owasp.py:422` |
| Any other `/api/` path, file reply that is not a PDF | `default-src 'none'; sandbox` | `backend/app/middleware/owasp.py:421`, `backend/app/middleware/owasp.py:422` |
| Any other `/api/` path, PDF reply | `default-src 'none'` (no `sandbox`, because the browser's PDF viewer refuses to run sandboxed) | `backend/app/middleware/owasp.py:420`, `backend/app/middleware/owasp.py:421` |
| All other paths (documentation, static, root) | `default-src 'self'; frame-ancestors 'none'; object-src 'none'` | `backend/app/middleware/owasp.py:426` |

The headers on the browser-facing pages of the Next.js frontend are set by that application, not by this middleware, and are outside this document.

## 7. File-response hardening

An uploaded file comes back through download routes. The uploader chooses the file name and the declared type, so neither is trusted. `harden_file_response` runs only in the `/api/` branch of the header step, so not for non-API paths, not for replies to `OPTIONS`, and not for the approval-email page when the route sets its own policy (`backend/app/middleware/owasp.py:411` to `backend/app/middleware/owasp.py:418`). It fixes the type from the file extension (`backend/app/middleware/file_safety.py:1` to `backend/app/middleware/file_safety.py:18`, `backend/app/middleware/file_safety.py:97` to `backend/app/middleware/file_safety.py:129`).

| Case | Treatment | Source |
|---|---|---|
| JSON or empty body without a file name | Not a file; no change | `backend/app/middleware/file_safety.py:105`, `backend/app/middleware/file_safety.py:106` |
| Extension in `INLINE_SAFE`: pdf, common images (png, jpg, jpeg, jfif, gif, webp, bmp), common media (mp4, m4v, webm, mov, mp3, wav, ogg), txt, log, csv | The exact type of the extension; text types are sent as `text/plain; charset=utf-8` (csv as `text/csv; charset=utf-8`) | `backend/app/middleware/file_safety.py:25` to `backend/app/middleware/file_safety.py:33` |
| Extension in `TEXT_VIEW_EXTENSIONS`: web pages (html, htm, xhtml, shtml, xht, mht, mhtml), xml, xsl, xslt, svg, script and code types (js, mjs, cjs, jse, ts, tsx, jsx, json, css, md, py, php, asp, aspx, jsp, bat, cmd, ps1, psm1, psd1, vbs, vbe, wsf, wsh, hta, sh, reg, sql), configuration types (ini, cfg, conf, yaml, yml, toml, properties) and machine-tool types (nc, gcode, tap, iges, igs) | Sent as `text/plain; charset=utf-8`, so the text is shown and nothing runs | `backend/app/middleware/file_safety.py:38` to `backend/app/middleware/file_safety.py:44` |
| Extension in `DOWNLOAD_ONLY`: Office (doc, docx, xls, xlsx, ppt, pptx), archives (zip, rar, 7z), CAD (dwg, dxf, step, stp, stl, sldprt, sldasm, slddrw, ipt, iam, idw), heic, heif, tif, tiff, avi, mkv | Their type; an `inline` disposition is rewritten to `attachment` | `backend/app/middleware/file_safety.py:47` to `backend/app/middleware/file_safety.py:60`, `backend/app/middleware/file_safety.py:112` to `backend/app/middleware/file_safety.py:115` |
| Any other extension (for example programs) | `application/octet-stream` with `attachment; filename="..."`; quotes and backslashes are removed from the name | `backend/app/middleware/file_safety.py:91` to `backend/app/middleware/file_safety.py:94`, `backend/app/middleware/file_safety.py:116`, `backend/app/middleware/file_safety.py:117` |
| No file name and a type in the safe list (json, text/plain, csv, event-stream, pdf, octet-stream, zip, common images, `video/`, `audio/`, `application/vnd.`, msword) | Kept; `text/` types get `charset=utf-8` | `backend/app/middleware/file_safety.py:63` to `backend/app/middleware/file_safety.py:68`, `backend/app/middleware/file_safety.py:124` to `backend/app/middleware/file_safety.py:127` |
| No file name and any other type (html, xml, svg, script) | Forced to `application/octet-stream` with `attachment`, except `image/svg+xml` on a path that ends `/qr.svg` (server-drawn QR codes) | `backend/app/middleware/file_safety.py:122` to `backend/app/middleware/file_safety.py:129` |

The module states that uploads of every format are accepted (owner decision of 2026-11-12) and that this hardening is the guard (`backend/app/middleware/file_safety.py:17`). There is no content scan for malware in the middleware.

Routes that build their own response use `file_headers` from `backend/app/core/file_headers.py`. It removes control characters, slashes and backslashes from the name, writes an ASCII fallback name and an RFC 5987 UTF-8 name, takes the type from the extension tables of the middleware and never from the stored MIME type, honours `inline` only for `INLINE_SAFE` extensions, and adds `X-Content-Type-Options: nosniff` (`backend/app/core/file_headers.py:20` to `backend/app/core/file_headers.py:47`). The module is called in the download routes of the Accounts, CRM, ERP, Maintenance, Procurement, Quality and Store modules (search `file_headers(` under `backend/app/modules`). Three other places build their own headers: Design uses its own `_content_disposition` (`backend/app/modules/design/routes/revisions.py:78`, used at `backend/app/modules/design/routes/revisions.py:267`), Electrical uses `inline_file_headers`, which always sends "inline" (`backend/app/modules/electrical/service.py:415`), and the R&D hydraulic tool uses its own `_content_disposition` (`backend/app/modules/rnd/tools/hydraulic/api.py:47`). For these, the response-header step of the filter (section 7) is the remaining guard.

## 8. Log redaction

Signed links carry their proof in the query string: `token` (share links), `t` (approval email links) and `code` (the Microsoft one-time sign-in code). The access log and the filter's own warnings print URLs, so a reader of the logs could otherwise open a live link. `redact_urls` replaces the value of `access_token`, `id_token`, `token`, `code` and `t` in a query string with `REDACTED`. `RedactSecretsFilter` applies it to the message and to every string argument of a log record and is attached to the `uvicorn.access` logger once (`backend/app/middleware/log_redaction.py:1` to `backend/app/middleware/log_redaction.py:48`). It is installed when `owasp.py` is imported, and again, harmlessly, by the approval-mail route (`backend/app/middleware/owasp.py:39`, `backend/app/middleware/log_redaction.py:10` to `backend/app/middleware/log_redaction.py:13`).

The filter is attached only to `uvicorn.access` (`backend/app/middleware/log_redaction.py:23`). The application's own loggers apply `redact_urls` explicitly where they print a URL, for example in the filter's injection warning (`backend/app/middleware/owasp.py:553`).

## 9. Cross-origin policy (CORS) and host check

| Setting | Value | Source |
|---|---|---|
| Allowed origins | The comma list in `ALLOWED_ORIGINS`. The default in code is a list of local development origins (`ALLOWED_ORIGINS` in `config.py`). The code comment says production must override it | `backend/app/core/config.py:38` to `backend/app/core/config.py:41`, `backend/app/main.py:582` |
| Credentials | Allowed (`allow_credentials=True`) | `backend/app/main.py:583` |
| Methods | GET, POST, PUT, PATCH, DELETE, OPTIONS | `backend/app/main.py:584` |
| Request headers | Authorization, Content-Type, X-Requested-With, X-Record-Refs, X-Lock-Version, X-User-Active, Idempotency-Key | `backend/app/main.py:585` |
| Exposed response headers | X-Reports-Skipped, Content-Disposition | `backend/app/main.py:586` |
| Allowed hosts | The comma list in `ALLOWED_HOSTS`. The default in code is a list of local and test host names (`ALLOWED_HOSTS` in `config.py`) | `backend/app/core/config.py:42`, `backend/app/main.py:590` to `backend/app/main.py:593` |

A new custom request header that a browser client sends must be added to the list at `backend/app/main.py:585`, otherwise a cross-origin preflight refuses it. The `HEAD` method is accepted by the filter (`backend/app/middleware/owasp.py:113`) but is not in the CORS method list.

## 10. Cross-site request check (CSRF origin check)

Auth cookies are `SameSite=None` when `SECURE_COOKIES` is on, which the Teams iframe needs, so a browser attaches them to cross-site requests. CORS alone does not stop a cross-site form post from reaching the route. `CSRFOriginMiddleware` closes this (`backend/app/middleware/csrf.py:1` to `backend/app/middleware/csrf.py:13`).

| Rule | Behaviour | Source |
|---|---|---|
| Methods checked | `POST`, `PUT`, `PATCH`, `DELETE` on `/api/` paths | `backend/app/middleware/csrf.py:21`, `backend/app/middleware/csrf.py:41`, `backend/app/middleware/csrf.py:45` |
| Exempt path | `/api/v1/auth/callback` | `backend/app/middleware/csrf.py:23` |
| Only cookie requests | A request without a `session_token=` or `refresh_token=` cookie is passed on (Bearer-only clients) | `backend/app/middleware/csrf.py:22`, `backend/app/middleware/csrf.py:50` to `backend/app/middleware/csrf.py:53` |
| Source of the request | The `Origin` header; the literal `null` is treated as an untrusted source; when `Origin` is absent, the scheme and host of `Referer` | `backend/app/middleware/csrf.py:55` to `backend/app/middleware/csrf.py:64` |
| No `Origin` and no `Referer` | Passed on, on the reasoning that a browser always sends `Origin` on a cross-site post | `backend/app/middleware/csrf.py:65` to `backend/app/middleware/csrf.py:68` |
| Allowed | The origin is in `ALLOWED_ORIGINS`, or its host equals the request `Host` or an `X-Forwarded-Host` entry | `backend/app/middleware/csrf.py:70` to `backend/app/middleware/csrf.py:80` |
| Refused | 403 | "Request blocked: it came from <origin or referer>, which is not an allowed portal origin. If this is a legitimate portal URL, add it to ALLOWED_ORIGINS on the server." | `backend/app/middleware/csrf.py:82` to `backend/app/middleware/csrf.py:94` |

Order note: the middleware sits inside the OWASP filter, so a request that carries no token at all is refused with 401 first (section 3) and a cookie-authenticated cross-site post reaches the CSRF layer.

## 11. Idempotency-Key (no double save)

A save that reached the server but whose reply was lost must not be saved twice when the person presses Save again. The portal sends an `Idempotency-Key` on every `POST`, `PUT` and `PATCH`; the middleware stores the first result for 24 hours and replays it (`backend/app/middleware/idempotency.py:1` to `backend/app/middleware/idempotency.py:20`).

### 11.1 Server rules

| Rule | Value | Source |
|---|---|---|
| Methods | `POST`, `PUT`, `PATCH` | `backend/app/middleware/idempotency.py:36`, `backend/app/middleware/idempotency.py:159` |
| Header | `Idempotency-Key`, 8 to 100 characters from letters, digits, `-` and `_` | `backend/app/middleware/idempotency.py:35`, `backend/app/middleware/idempotency.py:37` |
| Skipped path prefix | `/api/v1/auth/` | `backend/app/middleware/idempotency.py:42`, `backend/app/middleware/idempotency.py:164` |
| No header | The request runs as before | `backend/app/middleware/idempotency.py:164` |
| Not signed in | The request runs; the route answers 401 itself | `backend/app/middleware/idempotency.py:171` to `backend/app/middleware/idempotency.py:173` |
| Keys are per user | The user key is `u<sub>` from the verified access token (cookie `session_token` or Bearer header), or a SHA-256 prefix of the token when there is no `sub` claim. One user cannot replay another's reply | `backend/app/middleware/idempotency.py:55` to `backend/app/middleware/idempotency.py:71` |
| Storage | Table `idempotency_records` with columns including `user_key`, `idem_key`, `method`, `path` (cut at 500 characters), `state`, `response_status`, `response_type`, `response_body` | `backend/app/modules/main/models/idempotency_record.py:16`, `backend/app/middleware/idempotency.py:95` |
| Lifetime of a stored result | 24 hours (`TTL`). Expired rows are purged on every 500th claim | `backend/app/middleware/idempotency.py:38`, `backend/app/middleware/idempotency.py:92` to `backend/app/middleware/idempotency.py:94` |
| First attempt abandoned | A row still `in_progress` after 5 minutes is deleted and the retry runs | `backend/app/middleware/idempotency.py:40`, `backend/app/middleware/idempotency.py:108` to `backend/app/middleware/idempotency.py:113` |
| What is stored | A 2xx reply whose type contains `json` or `text` and whose body is not over 2 MB (`MAX_STORED_BODY`) and decodes as UTF-8 | `backend/app/middleware/idempotency.py:41`, `backend/app/middleware/idempotency.py:120` to `backend/app/middleware/idempotency.py:138`, `backend/app/middleware/idempotency.py:228` |
| What frees the key | A failed save (not 2xx) and file or download replies delete the row, so a corrected save runs again | `backend/app/middleware/idempotency.py:145` to `backend/app/middleware/idempotency.py:148` |
| Table missing or database error | Fails open: the request continues without protection and the error is logged | `backend/app/middleware/idempotency.py:19`, `backend/app/middleware/idempotency.py:178` to `backend/app/middleware/idempotency.py:180` |

### 11.2 Replies of the middleware

| Situation | Status | Body | Source |
|---|---|---|---|
| Key has the wrong shape | 400 | "The Idempotency-Key header must be 8-100 letters, digits, '-' or '_'. Reload the page and save again." | `backend/app/middleware/idempotency.py:168` |
| Same key, different method or path | 422 | "This save key was already used for a different action. Reload the page and save again." | `backend/app/middleware/idempotency.py:183`, `backend/app/middleware/idempotency.py:184` |
| First request still running | 409, `code: idempotency_in_progress` | "This save is still being processed on the server — wait a few seconds; it will not be saved twice." | `backend/app/middleware/idempotency.py:185` to `backend/app/middleware/idempotency.py:187` |
| First save succeeded but its JSON reply was too large to keep | 409, `code: idempotency_replayed`, header `idempotent-replayed: true` | "This was already saved. Reload the page to see it." | `backend/app/middleware/idempotency.py:139` to `backend/app/middleware/idempotency.py:144`, `backend/app/middleware/idempotency.py:188` to `backend/app/middleware/idempotency.py:190` |
| First save succeeded and was stored | The stored status, type and body, header `idempotent-replayed: true` | The first reply | `backend/app/middleware/idempotency.py:191` to `backend/app/middleware/idempotency.py:198` |

### 11.3 Client behaviour

The frontend client attaches the key to every `POST`, `PUT` and `PATCH` except paths that contain `/auth/` (`frontend/src/lib/api.ts:107` to `frontend/src/lib/api.ts:116`). The key is derived from a fingerprint of method, URL, parameters and data, so the same data resent after a lost reply carries the same key. Once a reply (success or a real error) arrives, the key is forgotten, so a deliberate second save with identical data is a new save (`frontend/src/lib/idempotency.ts:3` to `frontend/src/lib/idempotency.ts:10`, `frontend/src/lib/idempotency.ts:88` to `frontend/src/lib/idempotency.ts:97`). Pending keys are kept in browser local storage under the name `pr-idem-pending` for 23 hours (`frontend/src/lib/idempotency.ts:12`, `frontend/src/lib/idempotency.ts:13`) and are cleared at sign-out (`frontend/src/lib/idempotency.ts:99` to `frontend/src/lib/idempotency.ts:103`).

On a 409 with `idempotency_in_progress` the client waits 1.5 seconds and asks again, up to 8 times, and then reports the error while keeping the key. No reply at all (offline, timeout), a gateway answer (408, 502, 503, 504 without a `detail`) and 401 keep the key, so the retry cannot duplicate the save (`frontend/src/lib/api.ts:122` to `frontend/src/lib/api.ts:143`). A binary body gets a one-off key and is never reused (`frontend/src/lib/idempotency.ts:35`).

## 12. Stale-save protection (optimistic lock)

Two users who open the same document and save in turn must not silently overwrite each other. Documents of the types below carry a `lock_version` column used as the SQLAlchemy version column, so the update statement itself is conditional on the loaded version, and a `lock_changed_by_id` column (`backend/app/core/optimistic_lock.py:1` to `backend/app/core/optimistic_lock.py:15`).

| Locked document | API path prefix (after `/api/v1`) | Table | Source |
|---|---|---|---|
| Purchase order | `/p2p/purchase-orders/` | `p2p_purchase_orders` | `backend/app/core/optimistic_lock.py:27` |
| Production BOM | `/production/boms/` | `production_boms` | `backend/app/core/optimistic_lock.py:28` |
| Design BOM | `/design/boms/` | `design_boms` | `backend/app/core/optimistic_lock.py:29` |
| Journal entry | `/accounts/journal-entries/` | `journal_entries` | `backend/app/core/optimistic_lock.py:30` |
| Vendor invoice | `/accounts/vendor-invoices/` | `vendor_invoices` | `backend/app/core/optimistic_lock.py:31` |
| Employee profile (identified by user id in the URL) | `/hr/employees/` | `hr_employee_profiles` | `backend/app/core/optimistic_lock.py:32` |

The models are registered in `register_locked_models` (`backend/app/core/optimistic_lock.py:124` to `backend/app/core/optimistic_lock.py:135`), called at `backend/app/main.py:569`.

How it works:

1. The client sends the lock version it loaded as `X-Lock-Version` on `PUT`, `PATCH`, `POST` or `DELETE` to the document's URL (`frontend/src/lib/api.ts:92` to `frontend/src/lib/api.ts:97`, `backend/app/core/optimistic_lock.py:59` to `backend/app/core/optimistic_lock.py:72`).
2. The middleware puts the target (table, identifier, expected version) in a context variable (`backend/app/core/optimistic_lock.py:75` to `backend/app/core/optimistic_lock.py:92`).
3. Before the update statement a listener compares the stored version with the expected one. A mismatch raises `StaleRecordError`, unless the last change was made by the same user, which is treated as the user's own other tab and is not a conflict (`backend/app/core/optimistic_lock.py:95` to `backend/app/core/optimistic_lock.py:119`). The check runs once per record per request.
4. The listener also sets `lock_changed_by_id` to the acting user on every update (`backend/app/core/optimistic_lock.py:117`, `backend/app/core/optimistic_lock.py:118`).

A request without the header behaves as before, with no stale check (`backend/app/core/optimistic_lock.py:12`, `backend/app/core/optimistic_lock.py:60`). The database-level version column still protects two saves racing in the same instant.

Replies, both status 409 with `code: stale_record` (`backend/app/core/optimistic_lock.py:138` to `backend/app/core/optimistic_lock.py:149`):

| Cause | Message |
|---|---|
| Header version older than the stored one | "This <purchase order / BOM / journal entry / vendor invoice / employee record / record> was changed by <name or another user> at <dd-mm-yyyy hh:mm> after you opened it, so your save was not applied (it would have overwritten their changes). Reload the page to see the latest version, then re-apply your edits." (`backend/app/core/optimistic_lock.py:44` to `backend/app/core/optimistic_lock.py:56`) |
| Two saves in the same instant | "Someone else saved this record at the same moment, so your save was not applied. Reload the page to see their changes, then re-apply yours." (`backend/app/core/optimistic_lock.py:145`) |

## 13. Signed record references (middleware part)

`RecordRefMiddleware` rewrites JSON replies on `/api/` paths when the request header `X-Record-Refs` equals `1`. It buffers the body, passes it through `add_refs` (see [data-scope-visibility-and-record-links.md](data-scope-visibility-and-record-links.md)), and recomputes `Content-Length`. Replies that are not `application/json` pass unchanged, and a body that is not valid JSON is sent as it was (`backend/app/middleware/record_refs.py:1` to `backend/app/middleware/record_refs.py:49`). The portal client sends the header on every call (`frontend/src/lib/api.ts:25`). Scripts, tests and integrations that do not send it receive the plain response.

## 14. Error handling

### 14.1 Registered handlers

| Exception | Handler behaviour | Source |
|---|---|---|
| `HTTPException` | Returns its status and `detail`. On 403 it also stores a record of the refusal (method, path, detail, user, permission key) for the Security refusal log (see [security-settings-and-device-apps.md](security-settings-and-device-apps.md)) | `backend/app/middleware/error_handler.py:223` to `backend/app/middleware/error_handler.py:238` |
| `RequestValidationError` | 422, `detail` "Validation error" plus an `errors` list | `backend/app/middleware/error_handler.py:111` to `backend/app/middleware/error_handler.py:135`, `backend/app/middleware/error_handler.py:240` to `backend/app/middleware/error_handler.py:242` |
| `DBAPIError` and any other `Exception` | `error_handler` (section 14.2) | `backend/app/middleware/error_handler.py:244` to `backend/app/middleware/error_handler.py:250` |
| `StaleRecordError`, `StaleDataError` | 409 `stale_record` (section 12) | `backend/app/core/optimistic_lock.py:152` to `backend/app/core/optimistic_lock.py:159` |

### 14.2 Unexpected errors

| Case | Status | Message | Source |
|---|---|---|---|
| Database unreachable (connection exception class 08, server shutdown class 57P, or a refused connect with no state code, psycopg drivers only) | 503, header `Retry-After: 30` | "The database server is not reachable right now (it is restarting or down), so nothing was saved. Please wait a minute and try again — if it keeps happening, ask the administrator to check that the database server is running." No error record is written, because it would need the same database | `backend/app/middleware/error_handler.py:18` to `backend/app/middleware/error_handler.py:60` |
| Database rejected the data and `describe_db_error` can explain it | 400 or 409 with the explained text (section 14.3) | Explained message | `backend/app/middleware/error_handler.py:62` to `backend/app/middleware/error_handler.py:70` |
| Any other unexpected error | 500 with `error_id` | "Something went wrong on the server while handling this request, so nothing was saved. Please try again — if it keeps happening, report this error reference to support: <reference>." The reference is stored with the stack trace through `record_error` and is findable in Organization › System Monitor › System errors | `backend/app/middleware/error_handler.py:72` to `backend/app/middleware/error_handler.py:108` |

The exception text and trace are never sent to the browser in the 500 case (`backend/app/middleware/error_handler.py:97`).

### 14.3 Database error translation

`describe_db_error` maps PostgreSQL error codes to a status and a plain sentence that names the field (`backend/app/core/db_errors.py:125` to `backend/app/core/db_errors.py:201`). Field names are turned into words by removing `_id` and replacing underscores (`backend/app/core/db_errors.py:38` to `backend/app/core/db_errors.py:42`).

| Code | Meaning | Status | Message form | Source |
|---|---|---|---|---|
| 22001 | Text too long | 400 | "<Field> is too long — it can hold up to <limit> characters, but you entered <n>. Please shorten it by <n - limit> characters." When the field cannot be found: "One of the fields is too long — it can hold up to <limit> characters. Please shorten the longest text on this form and save again." or "One of the fields is too long. Please shorten it and save again." | `backend/app/core/db_errors.py:134` to `backend/app/core/db_errors.py:148` |
| 23502 | Required value missing | 400 | "<Field> is required. Please fill it in before saving." | `backend/app/core/db_errors.py:150` to `backend/app/core/db_errors.py:152` |
| 23505 | Duplicate value | 409 | "<Field> is already used by another record, and it has to be unique. Please enter a different value." | `backend/app/core/db_errors.py:154` to `backend/app/core/db_errors.py:161` |
| 23503, delete of a referenced row | Still linked | 409 | "This record is still linked to other records, so it can't be removed. Please delete or re-link those records first." | `backend/app/core/db_errors.py:167` to `backend/app/core/db_errors.py:171` |
| 23503, other | Linked record missing | 400 | "<Field> points to a record that no longer exists. Please refresh the page and select it again." | `backend/app/core/db_errors.py:172` to `backend/app/core/db_errors.py:175` |
| 23514 | Check rule | 400 | "<Field> is not allowed by the rule '<constraint>'. Please correct it and save again." | `backend/app/core/db_errors.py:177` to `backend/app/core/db_errors.py:184` |
| 22003 | Number out of range | 400 | "One of the numbers you entered is too large for the field it goes in. Please enter a smaller value." | `backend/app/core/db_errors.py:186` to `backend/app/core/db_errors.py:190` |
| 22P02, 22007, 22008 | Value in the wrong format | 400 | "One of the values isn't in the format the field expects — most often a date or a number typed as text. Please check the highlighted fields and save again." | `backend/app/core/db_errors.py:192` to `backend/app/core/db_errors.py:196` |
| 22012 | Division by zero | 400 | "A calculation divided by zero. Please check the quantities and rates you entered." | `backend/app/core/db_errors.py:198`, `backend/app/core/db_errors.py:199` |
| Any other code | Not explained | none | Falls back to the 500 handler | `backend/app/core/db_errors.py:201` |

### 14.4 Safe internal errors for routes

`internal_error(what, exc, fix, status_code)` in `backend/app/core/safe_errors.py` is the helper a route calls when a library step (document generation, spreadsheet or Graph call) fails. It writes the exception class, text and traceback to the `app.errors` log under an eight-character upper-case reference, and returns an `HTTPException` whose detail is the `what` text, the `fix` text and "(Reference <ref>.)". The default fix text is "Try again; if it keeps failing, tell IT the reference below." The default status is 500 (`backend/app/core/safe_errors.py:17` to `backend/app/core/safe_errors.py:21`). The library text itself is never sent to the browser, because it can contain file paths, table names, URLs or tokens (`backend/app/core/safe_errors.py:3` to `backend/app/core/safe_errors.py:5`). Unlike the 500 handler, this reference is stored only in the log, not in the System errors table. The function is called in a limited number of routes (search `internal_error(` under `backend/app/modules`).

## 15. Upload and import guards

### 15.1 Import files (Excel and CSV)

`backend/app/core/import_limits.py` is shared by the import routes (search `read_import_upload` and `check_import_bytes` under `backend/app/modules`).

| Guard | Value and behaviour | Source |
|---|---|---|
| File size | 10 MB (`MAX_IMPORT_BYTES`). The upload is read in 1 MB chunks and refused as soon as it passes the limit, so a large file never fills memory | `backend/app/core/import_limits.py:16`, `backend/app/core/import_limits.py:18`, `backend/app/core/import_limits.py:25` to `backend/app/core/import_limits.py:38` |
| Size message, status 413 | "'<file name or The file>' is larger than 10 MB, the most one import can take. Split it into smaller files (fewer rows each) and import them one by one." (the second function ends "Split it into smaller files and import them one by one.") | `backend/app/core/import_limits.py:36`, `backend/app/core/import_limits.py:37`, `backend/app/core/import_limits.py:47` |
| Zip bomb guard | A file starting with `PK` is read as a zip; if the unpacked entries total more than 200 MB (`MAX_UNZIPPED_BYTES`) it is refused with 413 before the spreadsheet library opens it | `backend/app/core/import_limits.py:17`, `backend/app/core/import_limits.py:48` to `backend/app/core/import_limits.py:58` |
| Zip message | "'<name>' unpacks to <n> MB, more than the 200 MB an import can take. Remove images or unused sheets, or split it into smaller files." | `backend/app/core/import_limits.py:57`, `backend/app/core/import_limits.py:58` |
| Unreadable zip | Passed on; the reader gives its own "could not open" message | `backend/app/core/import_limits.py:52`, `backend/app/core/import_limits.py:53` |
| Row limit helpers | `row_limit(max_rows)` returns `max_rows + 2` lines to read (header plus one extra), so an over-limit file is detected without reading the rest. `too_many_rows_message` reads "The file has more than <max_rows> rows — import at most <max_rows> at a time by splitting it." The `max_rows` value belongs to each import route | `backend/app/core/import_limits.py:61` to `backend/app/core/import_limits.py:68` |

Some routes pass a lower limit: bank statements use 5 MB (`backend/app/modules/accounts/routes/bank_statements.py:26`, `backend/app/modules/accounts/routes/bank_statements.py:88`).

### 15.2 Other upload limits found in the code

These limits are set in the routes themselves and are listed for completeness. Each is described with its module.

| Upload | Limit | Source |
|---|---|---|
| Word document upload (generated documents) | 25 MB, `.docx` only | `backend/app/modules/main/routes/documents.py:18`, `backend/app/modules/main/routes/documents.py:90`, `backend/app/modules/main/routes/documents.py:93` |
| Vendor documents | 10 MB each, 10 files per upload | `backend/app/modules/p2p/routes/vendors.py:433`, `backend/app/modules/p2p/routes/vendors.py:434` |
| Store item photo | 5 MB | `backend/app/modules/store/routes/item_photo.py:20` |
| Store stock entry attachments | 15 MB each, 10 files | `backend/app/modules/store/routes/stock_entries.py:32`, `backend/app/modules/store/routes/stock_entries.py:33` |
| Store batch test certificate | 15 MB | `backend/app/modules/store/routes/batches.py:28` |
| Quality complaint and inspection photos | 8 MB | `backend/app/modules/quality/routes/complaints.py:42`, `backend/app/modules/quality/routes/inspection_lots.py:416` |
| HR punches import, HR safety attachments | 15 MB | `backend/app/modules/hr/routes/punches.py:39`, `backend/app/modules/hr/routes/safety.py:65` |
| R&D technical offer | 25 MB | `backend/app/modules/rnd/services/technical_offers.py:50` |
| R&D requirement work and project task files | 10 files per action | `backend/app/modules/rnd/routes/requirement_work.py:77`, `backend/app/modules/rnd/routes/project_tasks.py:93` |
| Desktop app installer upload | 500 MB (see [security-settings-and-device-apps.md](security-settings-and-device-apps.md)) | `backend/app/modules/organization/services/desktop_app.py:39` |
| Mobile app package upload request | 260 MB (see [security-settings-and-device-apps.md](security-settings-and-device-apps.md)) | `backend/app/modules/organization/services/mobile_app.py:49` |

The process-wide cap for any multipart request is 10 GB at the filter (`backend/app/middleware/owasp.py:87`). Large document uploads to SharePoint have their own limits in `backend/app/utils/sharepoint.py:57` and `backend/app/utils/sharepoint.py:433`.

## 16. Configuration names

Only names are listed; values are set in the server environment and are not recorded here.

| Name | Used by | Default in code | Source |
|---|---|---|---|
| `ALLOWED_ORIGINS` | CORS, CSRF origin check, Teams audience list | Local development origins | `backend/app/core/config.py:39` |
| `ALLOWED_HOSTS` | Trusted host check | Local and test host names | `backend/app/core/config.py:42` |
| `TRUSTED_PROXIES` | Client IP derivation | Empty | `backend/app/core/config.py:48` |
| `TRUSTED_LOCAL_DEV` | Exemption of loopback from abuse checks | False | `backend/app/core/config.py:57` |
| `REDIS_URL` | Rate store selection | Unset (in-memory store) | `backend/app/middleware/rate_store.py:143` |
| `DOMAIN_EMAIL` | Company-user exemption domain | Empty; the filter then uses the company domain default | `backend/app/core/config.py:129`, `backend/app/middleware/owasp.py:257` |
| `SECURE_COOKIES` | Cookie flags. On a production or public deployment it is forced on and a warning is logged if it was explicitly false | False | `backend/app/core/config.py:138`, `backend/app/core/config.py:206` to `backend/app/core/config.py:229` |
| `ENVIRONMENT` (setting `environment`) | Documentation switched off when `production` | `development` | `backend/app/core/config.py:32` |

The weak-secret start-up refusal belongs to [authentication-and-sessions.md](authentication-and-sessions.md).

## 17. Rules and limits that block a user (summary)

A user can meet the following messages from this layer. The full text is in the sections above.

- 429 "Too many requests from your network without a sign-in ..." (section 3.2). Wording says "without a sign-in" but the bucket applies to any client that is not recognised as company staff, including a signed-in user who is not on the company domain.
- 429 account pause for record-ID guessing (section 3.2).
- 400 "Bad request." for a text that matches a signature (section 3.4).
- 422 for NaN or Infinity (section 3.6).
- 413 "Request body too large." and import size messages (sections 3.7 and 15).
- 409 stale record and idempotency messages (sections 11 and 12).
- 403 "Request blocked: ..." for a cross-origin cookie post (section 10).
- 400 and 409 database-explained messages (section 14.3).

## 18. Not built or not covered

- There is no antivirus or content scan of uploaded files. The guard decides how a file is served, not what it contains (`backend/app/middleware/file_safety.py:17`).
- There is no per-user rate limit for recognised staff. Staff are exempt from IP limits and are limited only by the record-guessing pause (`backend/app/middleware/owasp.py:296` to `backend/app/middleware/owasp.py:300`).
- No CSRF token is used. Protection relies on the origin check, on Bearer authentication that browsers do not attach automatically, and on cookie flags.
- Response headers of the Next.js pages are not set by the backend.

## 19. Code observations

1. The validation handler's comment says it returns only location, type and message to avoid leaking submitted input, and it builds a reduced list in `problems` for the log, but the response body returns `jsonable_encoder(exc.errors())`, the full list (`backend/app/middleware/error_handler.py:117` to `backend/app/middleware/error_handler.py:123`, `backend/app/middleware/error_handler.py:133`). The full list can contain the submitted value (`input`) and context. The reduced list is used only for logging.
2. The Redis store logs the full connection address at start (`backend/app/middleware/rate_store.py:94`). If the configured address contains credentials, they reach the log.
3. The Redis store methods have no error handling around the Redis calls, and the filter does not catch store errors (`backend/app/middleware/rate_store.py:96` to `backend/app/middleware/rate_store.py:136`, `backend/app/middleware/owasp.py:328` to `backend/app/middleware/owasp.py:345`). A Redis failure after start-up would surface as an unhandled error on each request. Fallback to memory happens only at start-up.
4. The SSRF test on `X-Forwarded-For` and `X-Real-IP` only fires when the header value itself starts with `http://` or `https://` (`backend/app/middleware/owasp.py:371`). A header that holds a plain address is not tested, so that part of the check is effective only against a URL placed in the header.
5. The `auth` bucket matches any path containing the text `/auth` (`backend/app/middleware/owasp.py:319`), not only paths under `/api/v1/auth/`. A path elsewhere that contains that text would fall in the five-per-minute bucket.
6. The 404 scan counter increments on every 404 and records a violation for each 404 at or above the limit of 30 per minute, not once per scan (`backend/app/middleware/owasp.py:380` to `backend/app/middleware/owasp.py:384`, `backend/app/middleware/owasp.py:697` to `backend/app/middleware/owasp.py:700`; `backend/app/middleware/rate_store.py:63` to `backend/app/middleware/rate_store.py:67`). Company users are not counted.
7. The multipart limit of 10 GB is very large compared with the other limits and applies to the request header value only; a request without `Content-Length` is not measured (`backend/app/middleware/owasp.py:87`, `backend/app/middleware/owasp.py:628`).
8. The SQL body filter refuses ordinary text that contains a listed phrase, for example a free-text remark with the words "delete from" followed by a word. The refusal is generic ("Bad request."), which gives a user no way to see why (`backend/app/middleware/owasp.py:142` to `backend/app/middleware/owasp.py:151`, `backend/app/middleware/owasp.py:609`).
9. `HEAD` is allowed by the filter but is not in the CORS method list (`backend/app/middleware/owasp.py:113`, `backend/app/main.py:584`). A cross-origin `HEAD` request would fail its preflight.
10. `SecurityErrorHandler` in `error_handler.py` defines three static methods that return fixed 401, 403 and 404 bodies, but no code in `setup_error_handlers` registers or calls them (`backend/app/middleware/error_handler.py:161` to `backend/app/middleware/error_handler.py:210`, `backend/app/middleware/error_handler.py:213` to `backend/app/middleware/error_handler.py:250`). Search under `backend/app` before relying on them.
11. `LoggingMiddleware` logs `request.client.host`, which is the direct peer, not the forwarded client address that the OWASP filter derives (`backend/app/middleware/error_handler.py:147`, `backend/app/middleware/owasp.py:218`).
12. `internal_error` stores its reference only in the application log; the 500 handler stores it in the System errors table. A support person searching the System errors screen for a reference from `internal_error` will not find it (`backend/app/core/safe_errors.py:19` to `backend/app/core/safe_errors.py:21`, `backend/app/middleware/error_handler.py:91` to `backend/app/middleware/error_handler.py:95`).

## 20. Open questions

1. Is `REDIS_URL` set in production, and how many backend workers run? Without it each worker keeps its own counters and bans. Looked at: `backend/app/middleware/rate_store.py:141` to `backend/app/middleware/rate_store.py:150`; the live value is not in the code.
2. Are `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES` and `ENVIRONMENT` set for production as the code expects (production override, the proxy address listed, `production` so the documentation routes are off)? The code defaults are local development values (`backend/app/core/config.py:32`, `backend/app/core/config.py:39`, `backend/app/core/config.py:42`, `backend/app/core/config.py:48`).
3. Should the validation handler return the reduced error list that the comment describes (observation 1)?
4. Should uploads be scanned for malware, given that every format is accepted by owner decision (`backend/app/middleware/file_safety.py:17`)?
5. Is the 5 requests per minute `auth` bucket intended to apply to a path that merely contains `/auth` (observation 5)?
