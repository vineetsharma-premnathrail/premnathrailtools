---
doc_id: ERP-SEC-006
title: Threat model
category: Security
status: Draft
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Developers, administrators, security reviewers, auditors
last_verified: 2026-11-26
review_cycle: Quarterly
---

# Threat model

## 1. Purpose and method
This document lists what the portal protects, who may attack it, where trust changes, and what is in place against each threat, using the STRIDE headings (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege). It is written at category level: it names mitigations and gaps but contains no attack steps. It replaces the 2026-08-31 version, which pre-dates refresh rotation, the permission matrix redesign, the approval engine and the automatic audit trail.

Status words: **Present** (control exists in code), **Partial**, **Gap** (known open item, see [Security review 2026-11](security-review-2026-11.md)), **Verify** (cannot be confirmed from code).

## 2. Assets
| Rank | Asset | Why it matters |
|---|---|---|
| 1 | The right to approve and to post money and stock (payments, bank files, journals, stock postings) | Direct financial loss and misstatement |
| 2 | Vendor rates and the customer price book | Commercial advantage |
| 3 | Personal data of staff (PAN, UAN, ESIC, Aadhaar last four, bank details, ID documents) | Legal duty and harm to individuals; see [Data protection](../14-audit-compliance/data-protection.md) |
| 4 | `SECRET_KEY` | Signs sessions, record references, share links, approval links, upload tokens |
| 5 | SharePoint documents and approval evidence | Business records |
| 6 | Customer, tender and engineering data (CRM, R&D, Design, BOM) | Trade secrets |
| 7 | Audit evidence (`audit_logs`, sign-in log) | Proof of who did what |

## 2.1 Actors
| Actor | Capability | Concern |
|---|---|---|
| Dishonest or curious employee (main actor) | Valid account, some permissions | Reads or changes beyond their role; self-approval; hiding actions |
| Tenant guest or member who can register apps | Microsoft token for the company tenant | Passing sign-in checks |
| Outside recipient of a share or approval link | Holds a link | Forwarding, reuse |
| Anonymous internet client | Only public routes | Scanning, flooding, guessing |
| Careless administrator | Wide permissions | Wrong settings, weak production configuration |
| Compromised laptop or phone | Open session | Use of a signed-in session |

## 3. Trust boundaries
```mermaid
flowchart LR
  subgraph Untrusted
    I[Internet clients]
    L[Email link holders]
  end
  subgraph Edge
    P[Reverse proxy]
    N[Next.js]
  end
  subgraph Core
    A[FastAPI]
    D[(PostgreSQL)]
  end
  subgraph Microsoft
    E[Entra ID]
    G[Graph / SharePoint]
  end
  I --> P --> N --> A
  L --> A
  A --> D
  A --> E
  A --> G
```
*Figure 1: trust boundaries. Table equivalent below.*

| Boundary | Crossed by | Guard |
|---|---|---|
| Internet to edge | All browser, Teams and app traffic | HTTPS, headers, rate limits, origin check |
| Edge to API | `/api` rewrite on the same host | Trusted-proxy setting decides whether forwarded addresses are believed |
| Link holder to API | Approval link, document share link | Signed single-purpose token; exact public paths only |
| API to database | Every query | Parameterised queries, schema validation |
| API to Microsoft | Sign-in, Graph, SharePoint, mail | Application identity with limited site access; tenant and audience checks on incoming tokens |

## 4. STRIDE table
| ID | Category | Threat | Mitigation present | Status | Gap or review theme |
|---|---|---|---|---|---|
| S1 | Spoofing | Forged session token | HS256 signature, 15-minute life, session id checked against a revocable session row; weak key stops start-up | Present | One key signs several token kinds |
| S2 | Spoofing | Token from another application accepted on Teams and mobile sign-in | Exact audience match, tenant and issuer match, RS256 signature | Partial | Fix is in the working tree; confirm released. Depends on tenant settings (Verify) |
| S3 | Spoofing | Teams token reuse | Signature, audience, tenant and expiry checked. No one-time-use check by owner decision 2026-10-27 | Accepted | Residual risk accepted by owner |
| S4 | Spoofing | Sign-in state forged or flooded | Random state in a signed, HttpOnly, 10-minute cookie bound to the starting browser; no server pool | Present (uncommitted change; confirm released) | Review items AUTH-2 and AUTH-3 |
| S5 | Spoofing | Wrong person mapped to an account | Account matched by email; company domain check when `DOMAIN_EMAIL` is set | Partial | Match by Azure object id; `DOMAIN_EMAIL` must be set in production (Verify) |
| S6 | Spoofing | Someone uses an unattended laptop | App password lock, idle timeout setting, session cap | Present | Idle timeout and cap default to off |
| S7 | Spoofing | Forged client address to dodge limits | Forwarded address believed only from `TRUSTED_PROXIES` | Present | Sign-in and audit logs read the first forwarded address directly |
| T1 | Tampering | SQL injection | Parameterised ORM queries; pattern scan as backup | Present | |
| T2 | Tampering | Stored script in rich text shown to another user | Plain-text API headers; no raw HTML from uploads | Gap | Rich-text notes not sanitised; pages have no script policy |
| T3 | Tampering | Unexpected fields and bad numbers | Pydantic schemas; NaN and Infinity refused | Partial | Mass-assignment checks only partly proven |
| T4 | Tampering | Formula or markup in exports and PDFs | Some exporters neutralise leading `=`, `+`, `-`, `@` | Gap | Many exports and PDF builders do not |
| T5 | Tampering | Payment sent to a changed bank account after approval | Vendor changes are audited | Gap | Bank file uses live vendor bank details |
| T6 | Tampering | Overwrite of an earlier attachment with the same name | | Gap | Upload replaces silently |
| T7 | Tampering | Concurrent or stale edit | Lock version, `X-Lock-Version`, 409 | Present | Only when the client sends the header |
| T8 | Tampering | Double submit | `Idempotency-Key` middleware, 24 hours | Present | |
| T9 | Tampering | Stock goes negative or posts to another plant | Ledger locks rows and refuses negative stock | Partial | Plant check missing on some posting routes |
| R1 | Repudiation | Change made with no record | Automatic audit trail for registered models; explicit rows in CRM, ERP, P2P and finance routes | Partial | Some ledgers and masters still lack a trail |
| R2 | Repudiation | Audit row edited or removed | No edit path for audit rows in the application | Present | No database-level immutability (Verify) |
| R3 | Repudiation | Approval denied later | Approval engine records step, decider, comment, channel (portal, email, delegation, escalation) | Present | Maker not always excluded on finance documents |
| R4 | Repudiation | Sign-in cannot be traced | Sign-in, blocked sign-in, sign-out logged with IP and device | Present | |
| I1 | Information disclosure | A user reads records outside their scope | Deny by default, data scope on lists and records | Partial | Several routes skip plant, buyer or role scope (price book, PO reports, HR registers and documents, stock reports) |
| I2 | Information disclosure | Raw SharePoint addresses leaked | Backend streams files after its own check | Present | |
| I3 | Information disclosure | Forwarded share link | Document-scoped token, 7 days | Accepted | Cannot be revoked (owner decision); token appears in access log |
| I4 | Information disclosure | Prices seen without the price grant | Price masking by tab grant | Partial | Some lookups bypass the switch |
| I5 | Information disclosure | Personal data in logs | Audit trail masks PAN, UAN, ESIC, Aadhaar, account numbers and passwords | Partial | Validation errors can log submitted values; raw exception text in some responses |
| I6 | Information disclosure | Personal data at rest | HTTPS, authorization, database access control, encrypted backups | Accepted | No field-level encryption (decision pending) |
| I7 | Information disclosure | Server-side request forgery | Private and loopback addresses refused in query values and forwarding headers | Partial | PDF builder can fetch images named in user text |
| I8 | Information disclosure | Errors reveal internals | Real-reason messages with an error reference | Partial | A few responses echo exception text |
| D1 | Denial of service | Flooding | Rate buckets, IP ban, record-guess pause | Present | Per-IP limits do not apply to company-token requests |
| D2 | Denial of service | Oversized upload or body | 512 KB JSON, 10 GB multipart | Partial | Imports read whole files before row caps |
| D3 | Denial of service | Slow requests | Logged above 5 seconds | Partial | Detection, not prevention |
| E1 | Elevation | Granting oneself more access | Role edit needs a tick; high-risk conflicts need a recorded reason; Partners told | Partial | Department and plant assignment edits lack "not yourself" guards |
| E2 | Elevation | Admin approves by role | Admin cannot decide a step; reassign only | Present | |
| E3 | Elevation | Workflow editor names self approver | Save-time check for named users | Gap | Role and permission rules not checked |
| E4 | Elevation | Edit scope bypass | Enforced in CRM and ERP | Gap | Not in Design, Electrical, Hydraulic, R&D |
| E5 | Elevation | Vulnerable software | Version pins | Gap | Frontend framework and two Python libraries have advisories; no scanning in the build |
| E6 | Elevation | Documents bypass four-eyes | Approval engine excludes requester | Gap | Some finance and engineering documents let the maker decide |

## 5. Mitigations worth stating on their own
1. Central approval engine with row locks, four-eyes, and email links that decide one step only.
2. Server-side session revocation: access tokens die with their session.
3. Signed record references so page links cannot be walked.
4. File-type hardening on every download.
5. Account pause on record-id guessing.
6. Production start-up refuses a weak `SECRET_KEY`.
7. Backups encrypted and test-restored (see [Backup and restore](../07-deployment/backup-restore.md); installed 2026-11-26, first restore test passed).

## 6. Review and update rules
Review this model quarterly and whenever a new sign-in method, integration, document-sharing mechanism, sensitive data type, module or permission model is added. When a gap closes, move its row to a "Closed" section with the date instead of deleting it.

## Open points
- verify: Purchase and P2P gate consistency (the 2026-08 version recorded a mismatch); the dormant `service_permissions` field.
- verify: whether production error responses hide stack traces (the error handler logs and shows an error reference; confirm on the live site).
- verify: database-level protection of `audit_logs` (permissions of the application role).
- Needs production data: approval workflow switches, `DOMAIN_EMAIL`, `TRUSTED_PROXIES`.

## Related documents
- [Security architecture overview](security.md) · [Authentication and sessions](authentication-and-sessions.md) · [Security review 2026-11](security-review-2026-11.md) · [Permission matrix](permission-matrix.md)
- [Audit trail](../14-audit-compliance/audit-trail.md) · [Controls and segregation of duties](../14-audit-compliance/controls-and-segregation-of-duties.md)
