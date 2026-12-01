---
doc_id: ERP-SEC-001
title: Security architecture overview
category: Security
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, administrators, auditors, security reviewers
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Security architecture overview

## 1. Purpose and scope
This document describes how security works in the Premnathrail Portal as the code stands on 2026-11-25. It replaces the 2026-08-31 guide, which described an older model (module-only access, no refresh rotation, API keys). Detail lives in the companion documents:

| Topic | Document |
|---|---|
| Sign-in, sessions, tokens, links | [Authentication and sessions](authentication-and-sessions.md) (ERP-SEC-002) |
| Rules for developers | [Secure development guidelines](secure-development-guidelines.md) (ERP-SEC-003) |
| Latest review (summary) | [Security review 2026-11](security-review-2026-11.md) (ERP-SEC-004) |
| How access is granted | [Permission matrix](permission-matrix.md) |
| Threats and mitigations | [Threat model](threat-model.md) |
| Audit trail, controls, data protection | [Audit and compliance](../14-audit-compliance/README.md) |

Design rule for the whole portal: **deny by default, the ticked grant decides, one central approval engine.** Findings in security reviews are places where a route skips that rule.

## 2. Layers
The portal is internet-facing. Only the Next.js process is public; it proxies `/api` to the FastAPI process on the same host, which talks to PostgreSQL, Microsoft Graph and SharePoint.

```mermaid
flowchart LR
  B[Browser / Teams tab / Android app] -->|HTTPS| P[Reverse proxy]
  P --> N[Next.js frontend and /api rewrite]
  N --> A[FastAPI backend]
  A --> D[(PostgreSQL)]
  A --> G[Microsoft Graph and SharePoint]
  A --> E[Entra ID sign-in]
```
*Figure 1: request path. Table equivalent below.*

| Layer | Responsibility | Where |
|---|---|---|
| Identity | Proves who the person is (Microsoft Entra ID). MFA and password rules are set in Entra, not in the portal. | `app/modules/main/routes/auth.py`, `app/auth/microsoft.py` |
| Session | Portal's own short access token plus revocable refresh session; app lock | `app/auth/jwt_handler.py`, `main/services/app_lock.py`, `organization/services/security.py` |
| Request guards | Origin check, injection patterns, size limits, rate limits, headers, file safety | `app/middleware/*` |
| Authorization | Permission tick per module, tab, feature and action; then data scope per record | `app/core/permissions.py`, `permission_registry.py`, `data_scope.py` |
| Business controls | Central approval engine, segregation of duties, period lock | `organization/services/approval_engine.py`, `core/sod_rules.py`, `accounts/services/fiscal.py` |
| Evidence | Automatic audit trail, sign-in log, refused-request log, error log | `core/audit.py`, `main/models/grc.py` |

## 3. Authentication (summary)
- Sign-in is Microsoft single sign-on only. The portal has no username and password login.
- Three entry paths share one session model: browser redirect (`/auth/microsoft-login`, `/auth/callback`), Teams silent sign-in (`/auth/teams-token`) and the Android app (same route).
- After sign-in the portal issues a 15-minute signed access token (it carries a session id) and a 30-day sliding refresh token. Both defaults can be changed in Organization > Security & Sessions.
- A person can also protect the portal with an **app password** (app lock) on top of Microsoft sign-in.
- Full behaviour: [Authentication and sessions](authentication-and-sessions.md).

## 4. Authorization model
| Concept | Rule |
|---|---|
| Admin | `role = admin` holds every permission. There is one portal admin, set by the server setting `PORTAL_ADMIN_EMAIL` (owner decision 2026-11-12). An Azure Global Administrator is not a portal admin. |
| Permission tick | A user's authority is the union of the ticks in their active roles, the default role and any extra grants. The tick alone decides (owner decision 2026-11-14). Ids look like `module:tab:action`; features use `module:tab.feature:action`. |
| Module and tab access | `require_app_access`, `require_tab_access`, `require_tab_action`, `require_feature_action` (in `app/core/permissions.py`) answer 403 with the permission id and a plain-words hint. |
| Data scope | Per module: own, assigned, department, plant, multiple plants, organization. A role that sets none gets `DEFAULT_DATA_SCOPE` (own + assigned + records the person approves). `apply_scope` on lists and `ensure_in_scope` on single records are the "which records" check. |
| Edit scope | A separate per-module level that decides which records a person may change (key `<module>:edit` on the role), never wider than the view scope (owner decision 2026-11-03). |
| Price and sensitive-field masking | Procurement masks price fields unless the tab grant allows prices (`p2p/pricing.py`); HR hides personal and statutory ID sections unless the matching feature is granted (`hr/routes/employees.py`). |
| Time-boxed access | A role or extra grant can carry a valid-from and valid-to date; a daily job removes expired access. |
| Frontend guards | They shape navigation only. The backend decides. |

Reference: [Permission matrix](permission-matrix.md) and the generated [Permission catalogue](../12-reference/permissions.md).

## 5. Approvals and segregation of duties
- Every document type that needs approval goes through the central approval engine (see [Approval types](../12-reference/approval-types.md)). Workflows start **off**; an admin switches each on (owner decision 2026-11-07). While a workflow is off, the requester is recorded as approver.
- With a workflow on and four-eyes active (`allow_self_approval` off), the requester and anyone named as the preparer cannot approve. Rows are locked while a step is decided.
- Being admin never lets someone decide a step (owner decision 2026-11-04). An admin can only **Reassign approver**, and cannot reassign to themselves.
- Partners (`is_partner`, set only in Company Info > Partners) are the top approval level.
- Coded segregation-of-duties rules (`core/sod_rules.py`) block a role assignment that creates a high-risk conflict unless a reason is recorded.
- See [Controls and segregation of duties](../14-audit-compliance/controls-and-segregation-of-duties.md).

## 6. Secrets handling
Secrets are read by name from environment variables (and a local `.env` that is never committed). Documents never contain values.

| Name | Purpose |
|---|---|
| `SECRET_KEY` | Signs session access tokens, record references, share links, approval-email links and upload tokens. The app refuses to start in production, or with any public address, when it is empty, a placeholder or shorter than 32 characters. |
| `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_REDIRECT_URI` | Microsoft sign-in and Graph |
| `AZURE_API_AUDIENCES` | Extra exact audiences accepted on Teams and mobile sign-in tokens |
| `DOMAIN_EMAIL` | Restricts sign-in to one company mail domain |
| `PORTAL_ADMIN_EMAIL` | The single portal admin |
| `DATABASE_URL` (`database_url`) | Database connection |
| `GSTINAPI_KEY` | GSTIN lookup |
| `ALLOWED_ORIGINS`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES`, `SECURE_COOKIES`, `ENVIRONMENT`, `TRUSTED_LOCAL_DEV` | Network and cookie behaviour. See [Configuration](../12-reference/configuration.md). |

Limits: only `SECRET_KEY` is strength-checked at start. One `SECRET_KEY` currently signs several token kinds (review finding, [ERP-SEC-004](security-review-2026-11.md)).

## 7. Transport and headers
| Control | Behaviour |
|---|---|
| HTTPS | Terminated at the reverse proxy; `Strict-Transport-Security` is set on every response. |
| Cookies | `HttpOnly`. With `SECURE_COOKIES` on: `Secure` and `SameSite=None` (needed inside Teams). Otherwise `SameSite=Lax`. The refresh cookie is limited to the `/api/v1/auth` path. |
| CORS | Allowed origins come from `ALLOWED_ORIGINS`; no wildcard. |
| Cross-site form posts | `CSRFOriginMiddleware` rejects POST, PUT, PATCH and DELETE carrying an auth cookie from an origin that is not allowed. |
| API responses | `Cache-Control: no-store`, `Content-Security-Policy: default-src 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`. Server-identifying headers are removed. |
| Portal pages | The Next.js app sets only a `frame-ancestors` policy (so Teams can embed it). There is no script policy for pages yet (open finding). |

## 8. Request protection (OWASP middleware)
`OWASPMiddleware` runs on every request. It rejects: unauthenticated API calls (except an explicit public list), disallowed methods and content types, collection-level DELETE and id-list DELETE, injection patterns in URL and selected headers, SQL patterns in small JSON bodies, NaN or Infinity numbers in JSON, private or loopback addresses in query values and forwarding headers, and oversized bodies (512 KB JSON, 10 GB multipart). Pattern matching is defence in depth; parameterised queries and Pydantic validation are the primary controls.

## 9. File safety
Uploaded files are never run by the browser. `harden_file_response` sets the type from the file extension, not from the uploader's claim: viewable safe types are shown, web pages and scripts are served as plain text, office and archive files download, everything else downloads as binary. File responses also carry a sandbox policy. Uploads of any format are allowed (owner decision 2026-11-12). Files live in SharePoint; the database holds pointers. The browser never receives a raw SharePoint address; the backend streams the file after its own permission check.

## 10. Rate limiting
| Bucket | Limit per IP | Applies to |
|---|---|---|
| `sso` | 600 per minute | sign-in, refresh, Teams routes, `/auth/me` (flood guard only, never IP-banned) |
| `auth` | 5 per minute | other `/auth` routes |
| `delete` | 10 per minute | DELETE |
| `write` | 40 per minute | POST, PATCH, PUT |
| `default` | 200 per minute | everything else |

Ten violations lead to a 10-minute IP ban (429 with Retry-After). Requests with a portal token signed for a company-domain account are not counted per IP, because the office shares one address. Instead, one account that gets 403 or 404 on 25 different records within 5 minutes is paused for 10 minutes (record-id guessing guard). The client address uses `X-Forwarded-For` only when the direct peer is listed in `TRUSTED_PROXIES`.

## 11. Logging and evidence
| Log | What it holds | Detail |
|---|---|---|
| Audit trail (`audit_logs`) | Who changed what, with before and after values | [Audit trail](../14-audit-compliance/audit-trail.md) |
| Sign-in log | Sign-in, blocked sign-in with reason, sign-out, app-lock events (in `audit_logs`, entity `login`) | Organization > Security & Sessions and user login history |
| Refused requests | Every 403 with the permission id (`permission_denials`), pruned after 90 days | System Monitor |
| Error log | Unhandled server errors with the error reference shown to the user (`system_error_logs`), pruned after 90 days | System Monitor |
| Request log | One line per 4xx and 5xx with a short request id; slow requests over 5 seconds | application log |

Approval-email links are redacted from the web server access log.

## 12. Microsoft Graph and SharePoint
The backend reaches SharePoint with an application identity (`Sites.Selected`), not the signed-in person's rights. The portal's own permission check therefore decides who may fetch a document. Teams sign-in may exchange the Teams token for a delegated Graph token (on-behalf-of); if that fails, sign-in still succeeds and only Graph-based features are affected.

## 13. Known gaps
The 2026-11-25 review scored 50 of 100 (grade D) with six High findings. Open themes are listed in [Security review 2026-11](security-review-2026-11.md). The three largest are authorization gaps on some routes, finance maker-checker gaps and outdated dependencies.

## Open points
- verify: whether the exact-audience check on Teams sign-in (`azure_api_audiences_set`) is committed and deployed; the working tree shows it, the review listed it as open.
- verify: production values for `ENVIRONMENT`, `SECURE_COOKIES`, `DOMAIN_EMAIL`, `TRUSTED_PROXIES`. They cannot be read from code.
- verify: that the ban window for the ten violations is 10 minutes (`BAN_DURATION_SECONDS = 600` in `app/middleware/owasp.py`; the 10-violation window itself is in `rate_store.py`).
- verify: idle timeout is measured from when the current session record was issued; each refresh issues a new record.
- The pre-2026-11 guide gave Purchase and P2P authorization as inconsistent; this was not re-checked here. See [Threat model](threat-model.md) open points.

## Related documents
- [Authentication and sessions](authentication-and-sessions.md) · [Secure development guidelines](secure-development-guidelines.md) · [Security review 2026-11](security-review-2026-11.md) · [Permission matrix](permission-matrix.md) · [Threat model](threat-model.md)
- [Audit and compliance](../14-audit-compliance/README.md)
- [Platform authorization architecture](../02-modules/platform/authorization-architecture.md) · [ADR 0002 Microsoft SSO](../11-decisions/0002-microsoft-sso.md) · [ADR 0004 Signed document share links](../11-decisions/0004-signed-document-share-links.md) · [ADR 0005 Role UI visibility rules](../11-decisions/0005-role-ui-visibility-rules.md)
- [Configuration](../12-reference/configuration.md) · [Backup and restore](../07-deployment/backup-restore.md)
