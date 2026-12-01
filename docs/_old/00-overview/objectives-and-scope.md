---
doc_id: ERP-OVR-002
title: Objectives and scope
category: Overview
status: Draft
version: 1.0
owner: Vineet Sharma (Project Lead)
audience: Sponsor, project lead, module authors, auditors
last_verified: 2026-11-25
review_cycle: On change
---

# Objectives and scope

This document is the single source for objectives and scope. The [BRD](BRD.md), [PRD](PRD.md), [Project Charter](PROJECT_CHARTER.md) and [Scope Document](SCOPE_DOCUMENT.md) must agree with it.

## 1. Objectives and success criteria
Targets marked "directional" were set at the start and are not yet measured. They need baseline data from production use.

| ID | Objective | Measurable success criterion | Evidence |
|---|---|---|---|
| OBJ-01 | One connected system along the core business flow | Every live module records its step of the flow in the portal; no live step needs a separate spreadsheet for the same record | Module requirement files |
| OBJ-02 | Controlled access | Target: every API route carries a permission and data-scope check (deny by default; project rule 21); permission registry test passes. verify: route-by-route coverage was not audited here | `backend/app/tests/test_permission_registry.py`, [permissions](../12-reference/permissions.md) |
| OBJ-03 | Central approvals | Every approval document type listed in [approval types](../12-reference/approval-types.md) runs through the approval engine; no module keeps its own approval logic | Approval types reference |
| OBJ-04 | Traceability | Create, change, delete, approval and permission changes are written to the audit log with user and time | Audit logs tab, ERP-AUD documents |
| OBJ-05 | No duplicate entry | A purchase line carries the Item Master item (`store_item_id`); a service material need becomes a requisition without retyping | P2P and Store requirements |
| OBJ-06 | Secure sign-in | All users sign in by Microsoft work account; no local passwords for normal users | [ADR 0002](../11-decisions/0002-microsoft-sso.md) |
| OBJ-07 | Documents in SharePoint | Business records link to SharePoint documents; generated business documents open as Word | Integration docs |
| OBJ-08 | Adoption (directional) | 80% of named users sign in at least weekly | verify: no measurement exists |
| OBJ-09 | Time saved (directional) | About 1 hour per user per week | verify: no measurement exists |
| OBJ-10 | Availability (directional) | Above 99.5% monthly | verify: no monitoring report reviewed |
| OBJ-11 | Responsiveness (directional) | Typical page loads in under 2 seconds | verify: see [performance](../01-architecture/) when written |
| OBJ-12 | Progressive roll-out | A new module goes live only after owner approval and module requirements | Section 4 |

## 2. In scope
| Area | Content (live unless marked) |
|---|---|
| Platform | Sign-in, users, roles and permissions, data scope, approval workflows and delegations, notifications, audit logs, security, system monitor |
| CRM | Customer organizations, inquiries, tenders, quotations, products, Knowledge Hub |
| R&D | Requirements from CRM, tasks, prototype and research projects, documents, engineering calculators |
| Procurement | Purchase requisitions, vendors, RFQ, purchase orders, MIS report |
| Store & Inventory | Item master, stock, GRN and quality-check flag, returns, issues, transfers, reservations, adjustments |
| Quality | Incoming inspection only (dashboard, My Inspections, Inspection Lots, Masters, Reports) |
| Project Management | All Projects (includes machine register), department board, tasks, milestones |
| Service Module | Service requests, contracts (AMC / CMC), reports, recycle bin |
| Finance & Accounting | Masters, journals, purchase and sales documents, payments, bank, GST, assets, costing, period and year close |
| Integrations | Microsoft Entra ID, Microsoft Graph, SharePoint, Teams, email |
| Clients | Web, Teams tab, Windows desktop app, Android app |
| Built, not live | Production, Maintenance, Electrical, Hydraulic & Pneumatic, HR & Admin, Design; Quality tabs listed as not live |

## 3. Out of scope and deferred
| Item | Position |
|---|---|
| Email client | Out. Outlook stays |
| Document storage platform | Out. SharePoint stays |
| Sign-in service | Out. Microsoft Entra ID stays |
| iPhone app and public app stores | Out (owner decision 2026-10-30; Android private distribution only) |
| Payroll | Out. Stays in the external payroll system; HR in the portal covers leave, attendance and employee records (owner decision, HR scope) |
| Customising modules, tables or views by admins | Out. Modules are coded, not configurable (owner decision) |
| Railway zone units, Region, merge and cleanup in CRM | Built then reverted on owner's order 2026-11-23; do not rebuild unasked |
| Wages and contractor bills in HR | Deferred |
| E-invoice generation and TDS | Finance holds e-invoice fields only; no TDS (owner decision, Finance standards) |
| Upcoming modules (section 2, last row) | Deferred until the owner asks |
| Unapproved departments and third-party ERP features | Out until approved |

## 4. Scope change rule
A module or feature enters scope when the owner approves it and its `requirements.md` exists. Major scope decisions need the sponsor named in the [Project Charter](PROJECT_CHARTER.md). Update this file, then the four dependent documents, then the ADRs in `docs/11-decisions`.

## 5. Assumptions
1. Microsoft services (Entra ID, SharePoint, Teams, Graph, email) stay available to the company.
2. Department heads supply process knowledge and test new modules.
3. Existing Excel data is cleaned before import; import duplicate rules are in the module documents.
4. About 200 internal users; the system is on the public internet behind sign-in.
5. The owner is the single decision maker for open points.

## 6. Constraints
| Constraint | Detail |
|---|---|
| Team | A single project lead drives development, with AI-assisted agents |
| Dates | No fixed final go-live date; roll-out is by priority |
| Runtime | Production runs Python 3.12; developers may use a newer Python locally, so imports must be checked before push |
| Release | A push to `main` deploys to production; push only on the owner's explicit yes |
| Rules | No SAP words or transaction codes in user text; Word-first documents; signed record links; real error messages; popups through a portal to `body` |
| Untouchable | R&D calculator pages and formulas |

## 7. Dependencies
| Dependency | Why it matters |
|---|---|
| Microsoft Entra ID, Graph, SharePoint, Teams | Sign-in, user sync, documents, notifications |
| Mail service | Approval emails with Approve and Reject links, reminders |
| PostgreSQL and the hosting platform | Data, deployment |
| Item Master | Purchase, store, BOM and quality lines depend on it |
| Vendor master (shared by Procurement and Finance) | Purchasing and payments |
| Approval engine and permission registry | Every module depends on them |

## 8. Project-level risks
| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-01 | Single-person dependency | Slow delivery, knowledge loss | This documentation set, ADRs, agent run records |
| R-02 | Scope grows faster than capacity | Half-finished modules | Live-modules-only rule, scope change rule |
| R-03 | Wrong permission or data scope | Data exposure | Deny by default, permission tests, access reviews, SoD checks |
| R-04 | Parallel sessions edit shared files | Broken deploys (migration chain, imports) | One alembic head, import checks, Manager-only edits to shared registries |
| R-05 | Secret leaked to git | Security incident | Secret scans, never commit env files; a past dev-only incident is closed (see [security](../04-security/security.md)) |
| R-06 | Production data loss or wrong database | Lost work | Backup and restore runbook; verify table count before restore ([backup-restore](../07-deployment/backup-restore.md)) |
| R-07 | Low adoption | No value | Training, how-tos, guided tours |
| R-08 | Poor legacy data | Wrong records | Import with duplicate rules and review |

## Open points
- verify: success criteria OBJ-08 to OBJ-11 have no measured baseline.
- verify: numbering and import limits per module are in module documents, not here.
- Owner to confirm the HR direction (employee records only versus wider HR).

## Related documents
[project-overview.md](project-overview.md), [SRS.md](SRS.md), [BRD.md](BRD.md), [PRD.md](PRD.md), [PROJECT_CHARTER.md](PROJECT_CHARTER.md), [SCOPE_DOCUMENT.md](SCOPE_DOCUMENT.md).
