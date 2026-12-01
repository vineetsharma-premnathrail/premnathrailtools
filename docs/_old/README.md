---
doc_id: ERP-GOV-004
title: Documentation home
category: Governance
status: Current
version: 2.0
owner: Vineet Sharma (Project Lead)
audience: Everyone
last_verified: 2026-11-25
review_cycle: Quarterly
---

# Premnathrail Portal documentation

The complete, controlled documentation of the Premnathrail Portal (ERP of Premnath Rail Tools). It is updated every Friday. Start with the [Documentation index](INDEX.md); the rules are in the [Documentation standard](DOCUMENT_CONTROL.md).

## What is where
| # | Folder | Content |
|---|---|---|
| 00 | [00-overview](00-overview/) | Project overview, objectives and scope, charter, BRD, PRD, SRS, stakeholders, glossary |
| 01 | [01-architecture](01-architecture/) | System architecture, HLD, LLD, deployment view, performance and scalability |
| 02 | [02-modules](02-modules/) | One folder per module: overview, requirements, workflows, inputs and outputs |
| 03 | [03-database](03-database/) | Database design, ER diagrams, relationships, indexes, migrations, data lifecycle |
| 04 | [04-security](04-security/) | Security architecture, authentication and sessions, permission model, threat model, security review summary |
| 05 | [05-integration](05-integration/) | Microsoft Graph, SharePoint, Teams, email, mobile and desktop apps, integration catalogue |
| 06 | [06-setup-and-development](06-setup-and-development/) | Developer setup, coding standards, project structure, configuration, code documentation guide |
| 07 | [07-deployment](07-deployment/) | Deployment, Docker, CI/CD, release process, server configuration, backup and restore |
| 08 | [08-testing](08-testing/) | Test plan, QA process, UAT, defect management |
| 09 | [09-operations](09-operations/) | Runbooks, monitoring, disaster recovery, maintenance, troubleshooting and known issues, error handling, change log, weekly update runbook |
| 10 | [10-user-and-admin](10-user-and-admin/) | User manual, administrator manual, FAQ, guide library |
| 11 | [11-decisions](11-decisions/) | Architecture decision records (never overwritten) |
| 12 | [12-reference](12-reference/) | **Generated** from the code: API, database dictionary, permissions, approval types, notifications, jobs, configuration, code, tests |
| 13 | [13-ui-ux](13-ui-ux/) | Design system, interaction patterns, content style, accessibility, responsive design |
| 14 | [14-audit-compliance](14-audit-compliance/) | Audit trail, controls and segregation of duties, statutory and data-protection compliance, compliance register |
| 15 | [15-api](15-api/) | API guide: conventions, authentication, errors, idempotency, record references |
| – | [releases](releases/) | One release note per version; weekly drafts in `releases/weekly` |
| – | [_tools](_tools/README.md), [_templates](_templates/) | Generators, checkers and templates for the Friday update |

## How the set stays correct
- **Generated reference:** facts that can drift (routes, tables, permissions, jobs, settings) are produced from the code by `python docs/_tools/refresh.py`. Narrative documents link to them.
- **Document control:** every controlled document carries an identity header (id, version, status, owner, last verified, review cycle).
- **Weekly cycle:** every Friday, see the [weekly runbook](09-operations/weekly-documentation-update.md).
- **History:** Git is the version history. Superseded documents are marked `Deprecated` with a pointer.

## Other material
| Folder | Note |
|---|---|
| `agent-runs/` | Working records of past requirements (evidence archive) |
| `erp-review/` | 2026-09 review archive |
| `module-guides/`, `videos/`, `videos_en/` | Business-user guides and training videos |
| `../old_docs/` | Legacy documentation; content is migrated only after it is verified in the code |
