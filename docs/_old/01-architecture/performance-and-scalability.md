---
doc_id: ERP-PRF-001
title: Performance and scalability
category: Performance
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, IT administrators, technical reviewers
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Performance and scalability

## 1. Purpose and how to read this document
This document records how the portal behaves under load **as built**, where the known hot spots are, and what could be done next. Three kinds of statements are kept apart:

| Label | Meaning |
|---|---|
| Fact | Read in code on `last_verified`; the file is named |
| `verify:` | Not provable from the repository (needs production or database access) |
| Proposed | A suggestion, not built and not decided |

The expected user base is about 200 employees plus a few external parties (brief). No measured production numbers are in the repository.

## 2. Process model (facts)
| Item | Fact | Source |
|---|---|---|
| Backend processes | One uvicorn process, no `--workers` option, so one worker | `docker-entrypoint.sh` |
| Frontend processes | One Node server (Next.js standalone) | `Dockerfile` |
| Concurrency inside the backend | One event loop; sync route handlers run in the framework thread pool; `async` handlers that call the synchronous database session block the loop while they query (for example `item_meta` in `modules/store/routes/items.py`) | FastAPI behaviour, route code |
| Database sessions | Synchronous SQLAlchemy; one session per request; `pool_pre_ping`, `pool_recycle=1800`; no explicit `pool_size` or `max_overflow` | `db/session.py` |
| Background pools | 8 threads for Teams pushes and notification e-mails | `utils/notifications.py` |
| Scheduler | `BackgroundScheduler` thread inside the same process, timezone Asia/Kolkata, 22 jobs | `main.py`, `core/jobs.py` |
| Job safety | Per-process guard plus PostgreSQL session advisory lock per job; `max_instances=1`, `coalesce=True`, misfire grace 3600 s, one catch-up run after restart | `core/jobs.py` |
| Compression | GZip for replies over 2048 bytes | `main.py` |
| Slow request log | Requests over 5000 ms are logged as warnings | `middleware/owasp.py` |
| Client time-out | Browser API client default 10 s; selected calls 120 s, 180 s or 600 s; Next.js proxy time-out 10 min | `frontend/src/lib/api.ts`, `next.config.ts` |

verify: the thread pool size and the pool limits in effect (SQLAlchemy defaults are 5 connections plus 10 overflow per process; the framework default is 40 worker threads). If 40 threads compete for 15 connections, requests wait for a connection. The error would show as a time-out, not a crash.

## 3. Lists: unbounded or paginated (facts)
| Endpoint family | Behaviour | Source |
|---|---|---|
| CRM inquiries, tenders, activities | `skip` and `limit` (default 200); no upper cap on `limit` | `modules/crm/routes/inquiries.py`, `tenders.py`, `activities.py` |
| CRM organizations | `skip` and `limit` (default 200); the "picker" mode returns every row | `modules/crm/routes/organizations.py` |
| P2P requests and purchase orders | `skip`, `limit` default 200, maximum 1000 | `modules/p2p/routes/p2p_requests.py`, `purchase_orders.py` |
| P2P project lookup | Fixed limit 1000 | `p2p_requests.py` |
| Store Item Master list | **Returns every matching item, no paging**; the code notes about 3 MB raw and 0.3 MB gzipped, and that it once hit the 10 s browser time-out on slow links | `modules/store/routes/items.py`, comment in `main.py` |
| Many lookup, dashboard and report routes | Plain `.all()` after filters; not all are unbounded in practice because filters narrow them | route files under `modules/*/routes` |

Pagination parameters appear in 28 route and service files; the generated [API reference](../12-reference/README.md) shows each route's parameters. Frontend pages that need many rows fit the table to the page (`useFitPageTable`) rather than loading by page, verify: which tables load all rows into the browser.

## 4. Indexes (facts)
- Models declare indexes with `index=True` or `Index(...)` in 188 model files (826 occurrences by text count). Business keys such as `users.email`, project serial number and PR/PO numbers are unique and indexed.
- The index narrative and the known gaps (for example polymorphic `related_id` columns) are in [../03-database/indexes.md](../03-database/indexes.md). That document is older than recent modules; treat the model files as the authority.
- Policy as practised: index foreign keys used in filters and every business number; no automated index review exists. verify: production slow-query log or `pg_stat_statements` to find missing indexes.

## 5. Locking and concurrency (facts)
| Mechanism | Purpose | Source |
|---|---|---|
| `lock_version` optimistic lock | A stale form cannot overwrite a newer save on six document types | `core/optimistic_lock.py` |
| Advisory transaction lock on a number prefix | Two creates never get the same number; they queue | `core/sequential_id.py` |
| Idempotency record per key | A retried save is not saved twice; adds one insert and one update per keyed save | `middleware/idempotency.py` |
| Advisory lock per job | A second instance skips a running job | `core/jobs.py` |
| Concurrency test for general-ledger posting | Exists, needs PostgreSQL | `tests/test_gl_posting_concurrency_pg.py` |

## 6. Limits and protections (facts)
Rate limits are per client address and per window of 60 seconds (`middleware/owasp.py`):

| Bucket | Limit | Applies to |
|---|---|---|
| auth | 5 | other `/auth` routes |
| sso | 600 | Microsoft and Teams sign-in, refresh, `/auth/me` |
| delete | 10 | DELETE |
| write | 40 | POST, PUT, PATCH |
| default | 200 | everything else (GET) |

- Requests that carry a portal token signed for a company-domain account are not rate limited, not counted as violations and not blocked by an address ban, because the whole office shares one public address.
- 10 violations ban an address for 10 minutes. 30 not-found replies within 60 seconds count as path scanning. One account that is denied 25 different records within 300 seconds is paused for 10 minutes (record-guessing guard).
- The rate store is in memory per process. `REDIS_URL` switches it to Redis only when the `redis` package is installed; it is not in `requirements.txt`, so the fallback is memory. Counters therefore reset on restart and are not shared across instances.
- Body limits: JSON up to 512 KB; multipart up to 10 GB at the backend; JSON bodies up to 64 KB are scanned for injection text; Next.js proxy accepts up to 200 MB; the Android installer route has its own cap (file 250 MB); the Windows installer goes browser to SharePoint directly.
- Content-type allow-list on writes: JSON, multipart, form, plain text. Bulk delete and collection delete are refused.
- App lock: five wrong app passwords lock the account for 15 minutes (`services/app_lock.py`).
- Android file download: 6 downloads per 10 minutes per user (`services/mobile_app.py`).

## 7. File handling (facts)
| Case | Path |
|---|---|
| Up to 20 MB (`DIRECT_UPLOAD_THRESHOLD` in `lib/largeUpload.ts`) | Browser to backend, then Graph. The backend validates extension, type, size (2 GB cap) and magic bytes. Up to 4 MB uses one Graph request, larger files use an upload session in 10 MB chunks |
| Over 20 MB | Browser to SharePoint directly in 10 MB chunks after the backend creates the session; the backend verifies size, type and head bytes afterwards. Cap 100 GB per file in the portal |
| Download, preview | Backend fetches from Graph and returns the bytes (Graph time-outs 30 to 180 s). The backend holds the file in memory while it relays it |
| Generated Word documents | Built in memory with python-docx, stored in SharePoint, edited in Word Online |
| Excel exports | openpyxl in memory |

## 8. Known hot spots
| # | Hot spot | Why | Evidence |
|---|---|---|---|
| H1 | Item Master list | Unpaged; payload grows with every item added | `items.py`, comment in `main.py` |
| H2 | Signed-reference middleware | Buffers and re-serialises every JSON reply that carries `X-Record-Refs` (the portal always sends it) | `middleware/record_refs.py` |
| H3 | Security middleware | Reads and scans request bodies up to 512 KB (JSON) before the route | `middleware/owasp.py` |
| H4 | Single process for web, documents and jobs | Word, PDF and report generation, MRP runs and Excel exports use the same CPU as normal requests | one uvicorn process |
| H5 | Morning job cluster | Twelve jobs run between 08:00 and 09:50 IST, when users also sign in | `main.py` |
| H6 | Nightly Entra user sync (02:00) | One Graph call per user for the manager, all started at once | `auth/microsoft.py` `list_azure_org_users` |
| H7 | `async` handlers with synchronous queries | Block the event loop during the query | for example `item_meta` |
| H8 | Rate limit address | If the proxy address is not trusted, every external visitor looks like the loopback address and shares one budget | `core/config.py` `TRUSTED_PROXIES`; verify production value |
| H9 | Connection pool | Default pool is small compared with the thread pool | `db/session.py`; see section 2 |

## 9. Capacity assumptions (all `verify:`)
| Assumption | Value to confirm |
|---|---|
| Named users | about 200 (brief) |
| Peak concurrent signed-in users | verify: measure from `user_sessions.last_used_at` |
| Peak requests per second | verify: from proxy logs |
| Largest tables and growth per month | verify: row counts of stock transactions, audit logs, notifications, job runs |
| Database size and instance size | verify |
| Container CPU and memory | verify |

## 10. Scaling options (all proposed)
| Option | What it needs | Risk |
|---|---|---|
| P1. Cap and page the Item Master list; add server-side search to pickers | Route and frontend change | Pickers that expect the full list must change |
| P2. Add an upper cap (`le=`) to every `limit` parameter | Small route changes | Clients that ask for more must page |
| P3. Raise the database pool and set it explicitly (`pool_size`, `max_overflow`) next to the thread count | One config change, measure first | More connections on the database |
| P4. Run several uvicorn workers | Move the scheduler to one place (a separate scheduler process or one designated worker), install Redis and the client package so rate limits are shared | Scheduler duplication is guarded by advisory locks but in-memory rate limits would diverge |
| P5. Separate worker for jobs and document generation | New container, same image, different command | Operations effort |
| P6. Read caching for slow reference lists | Needs an invalidation rule | Stale data |
| P7. Database tuning from slow-query evidence; add missing indexes by migration | Needs data from production | None if reviewed |
| P8. Horizontal containers | P4 plus sticky-free sessions (sessions already live in the database) | Idempotency and optimistic lock already rely on the database, so they are safe |

Order of effort proposed: P7 (evidence first), P1, P2, P3, then P4 only if measurements show CPU saturation.

## 11. Load-test plan (proposed)
1. **Scope:** a copy of production data on a non-production environment. Never test against production. No secrets in scripts; sign in with a test account.
2. **Tool:** any HTTP load tool (for example k6 or Locust). No load-test scripts exist in the repository.
3. **Scenarios:**
   - Sign-in and `/auth/me` and refresh storm at 08:30.
   - Browse lists: Item Master, inquiries, purchase requests, purchase orders.
   - Save a purchase request with 20 lines (with idempotency key).
   - Concurrent saves of the same purchase order (lock conflicts expected).
   - Upload 5 MB, 50 MB and 500 MB files.
   - Generate and open a managed Word document.
   - Excel exports and the MRP run while normal traffic continues.
4. **Load shape:** ramp 10, 25, 50, 100 concurrent users, 15 minutes each, then a one-hour soak at the expected peak.
5. **Measure:** latency percentiles per endpoint, error rate, backend CPU and memory, database connections in use, wait time for a connection, thread pool saturation, job run duration (`JobRun`).
6. **Exit criteria:** the budgets in section 12 are met at the expected peak with no pool exhaustion.

## 12. Performance budgets (proposed targets, not measured)
| Measure | Target |
|---|---|
| Page API call (list, 200 rows), 95th percentile | under 800 ms |
| Save (single record), 95th percentile | under 1 s |
| Item Master list payload (gzip) | under 300 KB, or paged |
| Sign-in to dashboard | under 3 s |
| Managed Word document generation | under 10 s |
| Excel export up to 10,000 rows | under 30 s |
| Any request logged as slow (over 5 s) | fewer than 1 in 1,000 |
| Backend error rate (5xx) | under 0.1 % |
| Database connection wait | under 100 ms at 95th percentile |
| Scheduled job duration | each under 5 minutes, none overlapping its next run |

## Open points
- verify: production values for `TRUSTED_PROXIES`, CPU, memory, database size and instance size.
- verify: framework thread pool size and SQLAlchemy pool in effect.
- verify: which frontend tables load all rows at once.
- verify: row counts and growth of the largest tables; whether old audit, notification and job tables need archiving beyond the 90-day prune of job runs, errors and denials.
- Decide whether to commit to a first load test before the next large module goes live.

## Related documents
- [Architecture](architecture.md), [Deployment view](deployment-view.md), [LLD](lld.md)
- [Database indexes](../03-database/indexes.md), [Scheduled jobs](../12-reference/scheduled-jobs.md)
- [Monitoring and alerting](../09-operations/monitoring-alerting.md)
