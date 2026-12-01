---
doc_id: ERP-SRS-000
title: System software requirements specification
category: Requirements
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Developers, testers, reviewers, auditors
last_verified: 2026-11-25
review_cycle: Quarterly
---

# System software requirements specification (SRS)

## 1. Purpose
This SRS states the system-level requirements of the Premnathrail Portal. Each module has its own detailed requirements file, listed in section 5. Numbers that the generator produces (routes, tables, permissions) are linked, not copied: see [reference](../12-reference/README.md).

## 2. Scope
The scope is in [objectives-and-scope.md](objectives-and-scope.md). In short: a web ERP with Teams, Windows and Android clients covering the core business flow described in [project-overview.md](project-overview.md).

## 3. User classes
| Class | Description | Detail |
|---|---|---|
| Portal admin | Manages company, users, roles; never approves by being admin | [stakeholders-and-roles.md](stakeholders-and-roles.md) |
| Partner | Top approval level, set in Company Info | same |
| Department head | Owns department work, releases, approvals | same |
| Assignee | Person a task, requirement or approval step is given to | same |
| Employee | Works inside the modules the role allows; self-service HR | same |
| External party | Receives an emailed approval link or a signed document link; no portal account | same |

## 4. Operating environment
| Item | Requirement |
|---|---|
| Client | Current browser, Microsoft Teams tab, Windows desktop app, Android app |
| Server | Docker image, Python 3.12, Node 22, PostgreSQL; internet-facing production behind HTTPS |
| Identity | Microsoft Entra ID single sign-on |
| Other services | Microsoft Graph, SharePoint, email |
| Time zone | Dates shown for IST users; stored per module (verify: UTC storage is not checked here) |

## 5. Functional areas
Each area links to its requirements file (`FR-<MOD>-NNN`). Files are written by the module authors; a link may not yet resolve while they are in progress.

| Area | Module code | Status | Requirements |
|---|---|---|---|
| CRM | CRM | Live | [requirements](../02-modules/crm/requirements.md) |
| Products | PRO | Live (inside CRM) | [requirements](../02-modules/products/requirements.md) |
| R&D | RND | Live | [requirements](../02-modules/rnd/requirements.md) |
| Design | DSN | Upcoming | [requirements](../02-modules/design/requirements.md) |
| Electrical | ELC | Upcoming | [requirements](../02-modules/electrical/requirements.md) |
| Hydraulic & Pneumatic | HYD | Upcoming | [requirements](../02-modules/hydraulic/requirements.md) |
| Engineering (shared BOM) | ENG | Plan only | [requirements](../02-modules/engineering/requirements.md) |
| Procurement (P2P) | P2P | Live | [requirements](../02-modules/p2p/requirements.md) |
| Purchase (retired name; now part of P2P) | P2P | Live | [requirements](../02-modules/p2p/requirements.md) |
| Vendors | VND | Live | [requirements](../02-modules/vendor/requirements.md) |
| Store & Inventory | STO | Live | [requirements](../02-modules/store/requirements.md) |
| Quality | QUA | Live (incoming slice) | [requirements](../02-modules/quality/requirements.md) |
| Production | PRD | Upcoming | [requirements](../02-modules/production/requirements.md) |
| Maintenance | MNT | Upcoming | [requirements](../02-modules/maintenance/requirements.md) |
| Service and Commissioning | SVC | Live | [requirements](../02-modules/service-commissioning/requirements.md) |
| Finance and Accounting | FIN | Live | [requirements](../02-modules/finance/requirements.md) |
| HR and Admin | HR | Upcoming | [requirements](../02-modules/hr/requirements.md) |
| Project Management | PRJ | Live | [requirements](../02-modules/projects/requirements.md) |
| Platform (sign-in, users, roles, organization) | PLT | Live | [requirements](../02-modules/platform/requirements.md) |
| Reports and documents | RPT | Live | [requirements](../02-modules/reports-documents/requirements.md) |

### 5.1 System-level functional requirements
| ID | Requirement | Verified in |
|---|---|---|
| FR-SYS-001 | The system signs users in through Microsoft Entra ID single sign-on | `backend/app/modules/main/routes/auth.py` |
| FR-SYS-002 | A user sees a tab or action only when a role or an extra grant gives `module:tab:action`; admins pass | `backend/app/core/permission_registry.py` |
| FR-SYS-003 | Data scope limits records per module: own, own + assigned, department, plant, multiple plants, entire organization; a role with no scope set gets own + assigned | `backend/app/core/data_scope.py` |
| FR-SYS-004 | Approvals run through one central engine; one workflow per document type; workflows start switched off and an admin switches each on | [approval types](../12-reference/approval-types.md) |
| FR-SYS-005 | Partners are the top approval level | [approval types](../12-reference/approval-types.md) (stages name Partner) |
| FR-SYS-006 | Page URLs carry signed record references; an edited link shows "Invalid link" | `backend/app/middleware/record_refs.py` |
| FR-SYS-007 | A repeated create request with the same Idempotency-Key does not save twice | `backend/app/middleware/idempotency.py` |
| FR-SYS-008 | Concurrent edits are detected (optimistic lock) | `backend/app/core/optimistic_lock.py` |
| FR-SYS-009 | Create forms keep a draft and show a draft banner | owner decision 2026-10-28; verify per form |
| FR-SYS-010 | Notifications go to the bell and, by role setting, to Teams and email | [notification events](../12-reference/notification-events.md) |
| FR-SYS-011 | Scheduled jobs send reminders and prune logs | [scheduled jobs](../12-reference/scheduled-jobs.md) |
| FR-SYS-012 | Generated business documents are Word first ("Save & Edit in Word"), PDF second | owner decision; per-module docs |
| FR-SYS-013 | Every list count chip filters its list on click | owner decision 2026-10-31; verify per page |
| FR-SYS-014 | Deleted records in modules with a Recycle Bin can be restored; items purge automatically (Service Module: 10 days) | permission registry comment for `erp:recycle_bin` |
| FR-SYS-015 | Users change their notification channels by role | Role editor > Notifications |

## 6. External interface requirements
| Interface | Requirement | Document |
|---|---|---|
| User interface | One design system; shared Select, FormSheet popups, ConfirmDialog and PromptDialog, no browser dialogs; popups through a portal to `body`; Back button is a pill, top right | `docs/13-ui-ux` |
| REST API | JSON over HTTPS; permission and data-scope check on every route | [API reference](../12-reference/README.md), `docs/15-api` |
| Microsoft Entra ID | Sign-in, user sync (`azure_user_sync` job) | [microsoft-graph](../05-integration/microsoft-graph.md) |
| SharePoint | Document storage through the backend | [sharepoint](../05-integration/sharepoint.md) |
| Teams | Tab app, silent sign-in, notifications | [teams](../05-integration/teams.md) |
| Email | Approval emails with Approve and Reject (confirm page, never approve on GET) | owner decision 2026-10-27 |
| Mobile | Android app using the same backend | `mobile/` |
| Desktop | Windows app downloaded from the portal's Windows app page | `desktop/` |

## 7. Non-functional requirements
| ID | Area | Requirement |
|---|---|---|
| NFR-SYS-001 | Security | Deny by default; no secret in git; CSRF origin check, OWASP header middleware and rate controls are active (`backend/app/middleware`) |
| NFR-SYS-002 | Security | Sessions are sliding (30 days, owner decision 2026-10-27); session list and revoke in Security & Sessions |
| NFR-SYS-003 | Security | Admin does not approve by being admin; segregation of duties is checked (Access Risk tab) |
| NFR-SYS-004 | Audit | Create, change, delete, approval and permission changes are logged (`backend/app/core/audit.py`); with user and time. verify: old/new values are stored for every module |
| NFR-SYS-005 | Audit | Job runs, errors and denied access are kept 90 days then pruned (`basis_log_prune`) |
| NFR-SYS-006 | Performance | Target page load under 2 seconds (directional; no measurement yet) |
| NFR-SYS-007 | Availability | Target above 99.5% monthly (directional); backups and restore runbook exist |
| NFR-SYS-008 | Usability | Real error messages (reason plus how to fix); plain business words; no SAP words or transaction codes |
| NFR-SYS-009 | Usability | Controls use the 34/28 px scale; `npm run test:ui` stays at 0 errors (owner decision 2026-10-24) |
| NFR-SYS-010 | Data retention | Business records and audit logs are kept; deletion is soft where a Recycle Bin exists. verify: no company-wide retention period has been set |
| NFR-SYS-011 | Data | One alembic head, one migration per change, linear chain |
| NFR-SYS-012 | Portability | Code must run on Python 3.12; imports for annotated types are checked (ruff F821, py312) |
| NFR-SYS-013 | Maintainability | Modular monolith; shared registries are edited by one owner at a time |

## 8. Constraints
See [objectives-and-scope.md](objectives-and-scope.md) section 6. R&D calculators are not changed.

## 9. Assumptions
See [objectives-and-scope.md](objectives-and-scope.md) section 5.

## 10. Requirement id scheme
| Prefix | Meaning | Example |
|---|---|---|
| `FR-<MOD>-NNN` | Functional requirement of a module | `FR-STO-012` |
| `NFR-<MOD>-NNN` | Non-functional requirement | `NFR-P2P-003` |
| `BR-<MOD>-NNN` | Business rule | `BR-FIN-007` |
| `SYS` as module | System-level, defined in this file | `FR-SYS-004` |

Ids are never reused. Module codes: CRM, PRO, RND, DSN, ELC, HYD, ENG, P2P, VND, STO, QUA, PRD, MNT, SVC, FIN, HR, PRJ, PLT, RPT. Each module requirement traces to a workflow step, a screen or API, and a test file (see [testing inventory](../12-reference/testing-inventory.md)).

## Open points
- verify: the "own + assigned" default is set by `settings.DEFAULT_DATA_SCOPE`; confirm its current value.
- verify: the `purchase`, `engineering`, `vendor`, `reports-documents` requirement files may not be created; remove the link if a module is merged.
- verify: audit scope per module and retention periods; ask the owner for a retention policy.

## Related documents
[project-overview.md](project-overview.md), [objectives-and-scope.md](objectives-and-scope.md), [stakeholders-and-roles.md](stakeholders-and-roles.md), [glossary.md](glossary.md), [../DOCUMENT_CONTROL.md](../DOCUMENT_CONTROL.md).
